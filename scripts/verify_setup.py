#!/usr/bin/env python3
"""
Verify that the scraper setup is correct.

Checks:
- Python dependencies
- MongoDB connection
- Redis connection
- Configuration loading
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


async def verify_setup():
    """Run verification checks."""
    print("🔍 Verifying scraper setup...\n")

    errors = []

    # Check 1: Import core modules
    print("✓ Checking imports...")
    try:
        from scraper.config import settings
        from scraper.db import db
        from scraper.models import Job, Result
        from scraper.scrapers import HttpScraper, ApiScraper
        from scraper.extractors import CssExtractor, XPathExtractor, JsonPathExtractor
        from scraper.pipeline import default_pipeline
        from scraper.rate_limiter import RateLimiter
        from scraper.worker import Worker

        print("  ✓ All core modules imported successfully")
    except ImportError as e:
        errors.append(f"Import error: {e}")
        print(f"  ✗ Import failed: {e}")

    # Check 2: Configuration
    print("\n✓ Checking configuration...")
    try:
        from scraper.config import settings

        print(f"  ✓ MongoDB URI: {settings.mongo_uri}")
        print(f"  ✓ Redis URL: {settings.redis_url}")
        print(f"  ✓ Job Queue: {settings.redis_job_queue}")
        print(f"  ✓ Worker concurrency: {settings.worker_concurrency}")
    except Exception as e:
        errors.append(f"Configuration error: {e}")
        print(f"  ✗ Configuration failed: {e}")

    # Check 3: MongoDB connection
    print("\n✓ Checking MongoDB connection...")
    try:
        from scraper.db import db

        await db.connect()
        health = await db.health_check()

        if health["status"] == "healthy":
            print(f"  ✓ MongoDB connected: {health['database']}")
            print(f"  ✓ Jobs count: {health.get('jobs_count', 0)}")
            print(f"  ✓ Results count: {health.get('results_count', 0)}")
        else:
            errors.append(f"MongoDB unhealthy: {health}")
            print(f"  ✗ MongoDB unhealthy: {health}")

        await db.disconnect()

    except Exception as e:
        errors.append(f"MongoDB connection error: {e}")
        print(f"  ✗ MongoDB connection failed: {e}")

    # Check 4: Redis connection
    print("\n✓ Checking Redis connection...")
    try:
        import redis.asyncio as redis
        from scraper.config import settings

        redis_client = redis.from_url(settings.redis_url, decode_responses=True)
        await redis_client.ping()
        print(f"  ✓ Redis connected: {settings.redis_url}")

        # Check queue
        queue_length = await redis_client.llen(settings.redis_job_queue)
        print(f"  ✓ Job queue length: {queue_length}")

        await redis_client.aclose()

    except Exception as e:
        errors.append(f"Redis connection error: {e}")
        print(f"  ✗ Redis connection failed: {e}")

    # Summary
    print("\n" + "=" * 50)
    if not errors:
        print("✅ All checks passed! Setup is complete.")
        print("\nNext steps:")
        print("  1. Start services: docker compose up -d")
        print("  2. Enqueue a test job: python scripts/enqueue_job.py ...")
        print("  3. Start worker: python scripts/run_worker.py")
        return 0
    else:
        print("❌ Setup incomplete. Please fix the following errors:\n")
        for error in errors:
            print(f"  • {error}")
        print("\nRefer to README.md for setup instructions.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(verify_setup())
    sys.exit(exit_code)
