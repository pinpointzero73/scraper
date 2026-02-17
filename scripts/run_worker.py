#!/usr/bin/env python3
"""
CLI script to run a scraper worker.

Usage:
    python scripts/run_worker.py
    python scripts/run_worker.py --log-level DEBUG
"""

import argparse
import asyncio
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scraper.config import settings
from scraper.worker import Worker


def main():
    """Parse arguments and start worker."""
    parser = argparse.ArgumentParser(description="Run a scraper worker")

    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default=settings.log_level,
        help="Logging level",
    )

    args = parser.parse_args()

    # Set up logging
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    logger = logging.getLogger(__name__)
    logger.info("Starting scraper worker...")
    logger.info(f"MongoDB: {settings.mongo_uri}")
    logger.info(f"Redis: {settings.redis_url}")
    logger.info(f"Queue: {settings.redis_job_queue}")

    # Create and run worker
    worker = Worker()

    try:
        asyncio.run(worker.start())
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down...")
    except Exception as e:
        logger.exception(f"Worker crashed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
