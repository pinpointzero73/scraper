#!/usr/bin/env python3
"""
CLI script to enqueue scraping jobs to Redis.

Usage:
    python scripts/enqueue_job.py --url "https://example.com" --type http --selectors '{"title": "h1"}'
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import redis.asyncio as redis

from scraper.config import settings
from scraper.models import Job, ScraperType


async def enqueue_job(
        url: str,
        scraper_type: str,
        selectors: dict,
        headers: dict | None = None,
        method: str = "GET",
        payload: dict | None = None,
) -> str:
    """
    Enqueue a scraping job to Redis.

    Args:
        url: Target URL
        scraper_type: Type of scraper ("http" or "api")
        selectors: Extraction configuration
        headers: Optional custom headers
        method: HTTP method
        payload: Optional request payload

    Returns:
        Job ID
    """
    # Create job
    job = Job(
        target_url=url,
        scraper_type=ScraperType(scraper_type),
        extractor_config={"fields": selectors},
        headers=headers or {},
        method=method,
        payload=payload,
    )

    # Generate job ID
    import hashlib
    import time

    job_id = hashlib.sha256(f"{url}{time.time()}".encode()).hexdigest()[:16]
    job.id = job_id

    # Connect to Redis
    redis_client = redis.from_url(settings.redis_url, decode_responses=True)

    try:
        # Push job to queue
        await redis_client.lpush(settings.redis_job_queue, job.model_dump_json())
        print(f"✓ Enqueued job {job_id}")
        print(f"  URL: {url}")
        print(f"  Type: {scraper_type}")
        print(f"  Queue: {settings.redis_job_queue}")

        return job_id

    finally:
        await redis_client.aclose()


def main():
    """Parse arguments and enqueue job."""
    parser = argparse.ArgumentParser(description="Enqueue a scraping job")

    parser.add_argument("--url", required=True, help="Target URL to scrape")
    parser.add_argument(
        "--type",
        choices=["http", "api"],
        default="http",
        help="Scraper type (http or api)",
    )
    parser.add_argument(
        "--selectors",
        required=True,
        help='Extraction selectors as JSON (e.g., \'{"title": {"selector": "h1", "type": "css"}}\')',
    )
    parser.add_argument(
        "--headers",
        help='Custom HTTP headers as JSON (e.g., \'{"Authorization": "Bearer token"}\')',
    )
    parser.add_argument("--method", default="GET", help="HTTP method (default: GET)")
    parser.add_argument("--payload", help="Request payload as JSON (for POST/PUT)")

    args = parser.parse_args()

    # Parse JSON arguments
    try:
        selectors = json.loads(args.selectors)
    except json.JSONDecodeError as e:
        print(f"✗ Invalid selectors JSON: {e}", file=sys.stderr)
        sys.exit(1)

    headers = None
    if args.headers:
        try:
            headers = json.loads(args.headers)
        except json.JSONDecodeError as e:
            print(f"✗ Invalid headers JSON: {e}", file=sys.stderr)
            sys.exit(1)

    payload = None
    if args.payload:
        try:
            payload = json.loads(args.payload)
        except json.JSONDecodeError as e:
            print(f"✗ Invalid payload JSON: {e}", file=sys.stderr)
            sys.exit(1)

    # Enqueue job
    try:
        asyncio.run(
            enqueue_job(
                url=args.url,
                scraper_type=args.type,
                selectors=selectors,
                headers=headers,
                method=args.method,
                payload=payload,
            )
        )
    except Exception as e:
        print(f"✗ Failed to enqueue job: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
