"""
MongoDB connection and collection management.

Provides async MongoDB client using motor and manages collections for jobs and results.
"""

import logging
from datetime import timedelta
from typing import Any

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, IndexModel

from scraper.config import settings

logger = logging.getLogger(__name__)


class Database:
    """MongoDB database manager with async motor client."""

    def __init__(self):
        self.client: AsyncIOMotorClient | None = None
        self.db: AsyncIOMotorDatabase | None = None

    async def connect(self) -> None:
        """Establish connection to MongoDB and set up indexes."""
        logger.info(f"Connecting to MongoDB at {settings.mongo_uri}")
        self.client = AsyncIOMotorClient(settings.mongo_uri)
        self.db = self.client[settings.mongo_db_name]

        # Verify connection
        await self.client.admin.command("ping")
        logger.info("MongoDB connection established")

        # Set up indexes
        await self._ensure_indexes()

    async def disconnect(self) -> None:
        """Close MongoDB connection."""
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")

    async def _ensure_indexes(self) -> None:
        """Create indexes for optimal query performance."""
        if self.db is None:
            raise RuntimeError("Database not connected")

        # Jobs collection indexes
        jobs_indexes = [
            IndexModel([("status", ASCENDING)], name="idx_status"),
            IndexModel([("created_at", ASCENDING)], name="idx_created_at"),
            IndexModel([("target_url", ASCENDING)], name="idx_target_url"),
            IndexModel(
                [("schedule", ASCENDING)],
                name="idx_schedule",
                partialFilterExpression={"schedule": {"$exists": True}},
            ),
        ]

        # Results collection indexes
        results_indexes = [
            IndexModel([("job_id", ASCENDING)], name="idx_job_id"),
            IndexModel([("status", ASCENDING)], name="idx_status"),
        ]

        # TTL index for automatic result expiration (if enabled)
        # This also serves as the scraped_at index
        if settings.result_ttl_days > 0:
            results_indexes.append(
                IndexModel(
                    [("scraped_at", ASCENDING)],
                    name="idx_scraped_at",
                    expireAfterSeconds=int(
                        timedelta(days=settings.result_ttl_days).total_seconds()
                    ),
                )
            )
        else:
            # Regular index without TTL
            results_indexes.append(
                IndexModel([("scraped_at", ASCENDING)], name="idx_scraped_at")
            )

        # Create indexes
        try:
            await self.db.jobs.create_indexes(jobs_indexes)
            logger.info("Jobs collection indexes created successfully")
        except Exception as e:
            logger.warning(f"Jobs indexes may already exist: {e}")

        try:
            await self.db.results.create_indexes(results_indexes)
            logger.info("Results collection indexes created successfully")
        except Exception as e:
            logger.warning(f"Results indexes may already exist: {e}")

    @property
    def jobs(self):
        """Get jobs collection."""
        if self.db is None:
            raise RuntimeError("Database not connected")
        return self.db.jobs

    @property
    def results(self):
        """Get results collection."""
        if self.db is None:
            raise RuntimeError("Database not connected")
        return self.db.results

    async def health_check(self) -> dict[str, Any]:
        """Check database health and return stats."""
        if not self.client:
            return {"status": "disconnected"}

        try:
            await self.client.admin.command("ping")
            jobs_count = await self.jobs.count_documents({})
            results_count = await self.results.count_documents({})

            return {
                "status": "healthy",
                "database": settings.mongo_db_name,
                "jobs_count": jobs_count,
                "results_count": results_count,
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {"status": "unhealthy", "error": str(e)}


# Global database instance
db = Database()
