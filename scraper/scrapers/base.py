"""
Base scraper with retry logic, timeout handling, and user-agent rotation.

All scrapers inherit from BaseScraper and implement the fetch() and extract() methods.
"""

import logging
import time
from abc import ABC, abstractmethod
from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from scraper.config import settings
from scraper.models import Job, Result, ResultStatus

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """
    Abstract base class for all scrapers.

    Provides common functionality:
    - HTTP client with timeout and redirect limits
    - Retry logic with exponential backoff
    - User-agent rotation
    - Response time tracking
    """

    def __init__(self):
        """Initialize scraper with HTTP client."""
        self.client = httpx.AsyncClient(
            timeout=settings.http_timeout_seconds,
            max_redirects=settings.http_max_redirects,
            follow_redirects=True,
            headers={"User-Agent": settings.http_user_agent},
        )

    async def close(self) -> None:
        """Close HTTP client."""
        await self.client.aclose()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(
            (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError)
        ),
        reraise=True,
    )
    async def fetch(
            self, url: str, method: str = "GET", **kwargs: Any
    ) -> httpx.Response:
        """
        Fetch URL with retry logic.

        Args:
            url: URL to fetch
            method: HTTP method (GET, POST, etc.)
            **kwargs: Additional arguments passed to httpx request

        Returns:
            httpx.Response object

        Raises:
            httpx.HTTPError: On HTTP errors after retries exhausted
        """
        logger.info(f"Fetching {method} {url}")
        response = await self.client.request(method, url, **kwargs)
        response.raise_for_status()
        return response

    @abstractmethod
    async def extract(self, response: httpx.Response, config: dict[str, Any]) -> dict[str, Any]:
        """
        Extract data from response.

        Args:
            response: HTTP response
            config: Extraction configuration

        Returns:
            Extracted data as dictionary
        """
        pass

    async def execute(self, job: Job) -> Result:
        """
        Execute scraping job.

        This is the main entry point that orchestrates:
        1. Fetching the target URL
        2. Extracting data using the configured extractors
        3. Building a Result object with metadata

        Args:
            job: Job definition

        Returns:
            Result object with extracted data or error information
        """
        start_time = time.time()

        try:
            # Build request kwargs
            request_kwargs: dict[str, Any] = {"headers": job.headers}
            if job.payload:
                request_kwargs["json"] = job.payload

            # Fetch response
            response = await self.fetch(
                str(job.target_url), method=job.method, **request_kwargs
            )

            # Calculate response time
            response_time_ms = int((time.time() - start_time) * 1000)

            # Extract data
            extracted_data = await self.extract(response, job.extractor_config)

            # Build result
            result = Result(
                job_id=job.id or "unknown",
                data=extracted_data,
                status=ResultStatus.SUCCESS,
                status_code=response.status_code,
                response_time_ms=response_time_ms,
                metadata={
                    "content_type": response.headers.get("content-type"),
                    "content_length": len(response.content),
                },
            )

            # Optionally store raw HTML
            if settings.store_raw_html and response.headers.get("content-type", "").startswith("text/html"):
                result.raw_html = response.text

            logger.info(
                f"Successfully scraped {job.target_url} in {response_time_ms}ms"
            )
            return result

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error scraping {job.target_url}: {e.response.status_code}")
            return Result(
                job_id=job.id or "unknown",
                status=ResultStatus.FAILED,
                status_code=e.response.status_code,
                error_message=f"HTTP {e.response.status_code}: {e.response.text[:200]}",
                response_time_ms=int((time.time() - start_time) * 1000),
            )

        except httpx.TimeoutException:
            logger.error(f"Timeout scraping {job.target_url}")
            return Result(
                job_id=job.id or "unknown",
                status=ResultStatus.FAILED,
                error_message=f"Request timeout after {settings.http_timeout_seconds}s",
                response_time_ms=int((time.time() - start_time) * 1000),
            )

        except Exception as e:
            logger.exception(f"Unexpected error scraping {job.target_url}")
            return Result(
                job_id=job.id or "unknown",
                status=ResultStatus.FAILED,
                error_message=f"{type(e).__name__}: {str(e)}",
                response_time_ms=int((time.time() - start_time) * 1000),
            )
