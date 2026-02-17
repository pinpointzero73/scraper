"""
Redis-based rate limiter with sliding window algorithm.

Enforces per-domain rate limits to avoid overwhelming target servers
and reduce the risk of being blocked.
"""

import logging
import time
from urllib.parse import urlparse

import redis.asyncio as redis

from scraper.config import settings

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    Sliding window rate limiter using Redis.

    Tracks request timestamps per domain and enforces configurable limits.
    """

    def __init__(self, redis_client: redis.Redis):
        """
        Initialize rate limiter.

        Args:
            redis_client: Async Redis client
        """
        self.redis = redis_client
        self.default_requests = settings.rate_limit_default_requests
        self.default_window = settings.rate_limit_default_window_seconds

    def _get_domain(self, url: str) -> str:
        """
        Extract domain from URL.

        Args:
            url: Full URL

        Returns:
            Domain (e.g., "example.com")
        """
        parsed = urlparse(url)
        return parsed.netloc or parsed.path

    def _get_key(self, domain: str) -> str:
        """
        Get Redis key for domain rate limit.

        Args:
            domain: Domain name

        Returns:
            Redis key
        """
        return f"rate_limit:{domain}"

    async def check_limit(
            self, url: str, max_requests: int | None = None, window_seconds: int | None = None
    ) -> tuple[bool, float]:
        """
        Check if request is allowed under rate limit.

        Args:
            url: Target URL
            max_requests: Maximum requests per window (None = use default)
            window_seconds: Time window in seconds (None = use default)

        Returns:
            Tuple of (allowed: bool, wait_time: float)
            - allowed: True if request can proceed
            - wait_time: Seconds to wait if not allowed (0 if allowed)
        """
        domain = self._get_domain(url)
        max_requests = max_requests or self.default_requests
        window_seconds = window_seconds or self.default_window

        key = self._get_key(domain)
        now = time.time()
        window_start = now - window_seconds

        try:
            # Use Redis sorted set with timestamps as scores
            # Remove old entries outside the window
            await self.redis.zremrangebyscore(key, 0, window_start)

            # Count requests in current window
            count = await self.redis.zcard(key)

            if count < max_requests:
                # Under limit - add this request
                await self.redis.zadd(key, {str(now): now})
                await self.redis.expire(key, window_seconds)
                return True, 0.0

            else:
                # Over limit - calculate wait time
                # Get oldest request in window
                oldest = await self.redis.zrange(key, 0, 0, withscores=True)
                if oldest:
                    oldest_time = oldest[0][1]
                    wait_time = (oldest_time + window_seconds) - now
                    wait_time = max(0, wait_time)
                else:
                    wait_time = window_seconds

                logger.warning(
                    f"Rate limit exceeded for {domain}: {count}/{max_requests} "
                    f"requests in {window_seconds}s window. Wait {wait_time:.1f}s"
                )
                return False, wait_time

        except Exception as e:
            logger.error(f"Rate limiter error for {domain}: {e}", exc_info=True)
            # On error, allow the request (fail open)
            return True, 0.0

    async def wait_if_needed(
            self, url: str, max_requests: int | None = None, window_seconds: int | None = None
    ) -> None:
        """
        Check rate limit and wait if necessary.

        Blocks until the request is allowed under rate limits.

        Args:
            url: Target URL
            max_requests: Maximum requests per window
            window_seconds: Time window in seconds
        """
        allowed, wait_time = await self.check_limit(url, max_requests, window_seconds)

        if not allowed and wait_time > 0:
            domain = self._get_domain(url)
            logger.info(f"Rate limiting {domain}: waiting {wait_time:.1f}s")
            await self._async_sleep(wait_time)

            # Re-check after waiting
            allowed, _ = await self.check_limit(url, max_requests, window_seconds)
            if not allowed:
                logger.warning(f"Still rate limited for {domain} after waiting")

    async def _async_sleep(self, seconds: float) -> None:
        """
        Async sleep.

        Args:
            seconds: Time to sleep
        """
        import asyncio

        await asyncio.sleep(seconds)

    async def get_stats(self, url: str) -> dict[str, int]:
        """
        Get rate limit statistics for a domain.

        Args:
            url: Target URL

        Returns:
            Dict with current request count and limit
        """
        domain = self._get_domain(url)
        key = self._get_key(domain)
        now = time.time()
        window_start = now - self.default_window

        try:
            # Clean old entries
            await self.redis.zremrangebyscore(key, 0, window_start)

            # Get current count
            count = await self.redis.zcard(key)

            return {
                "domain": domain,
                "current_requests": count,
                "max_requests": self.default_requests,
                "window_seconds": self.default_window,
            }

        except Exception as e:
            logger.error(f"Failed to get rate limit stats for {domain}: {e}")
            return {
                "domain": domain,
                "current_requests": 0,
                "max_requests": self.default_requests,
                "window_seconds": self.default_window,
                "error": str(e),
            }
