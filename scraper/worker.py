"""
Redis job consumer - main worker loop.

Consumes scraping jobs from Redis queue, executes them, and publishes status updates.
"""

import asyncio
import json
import logging
import signal
from typing import Any

import redis.asyncio as redis

from scraper.config import settings
from scraper.db import db
from scraper.models import Job, JobStatus, ScraperType
from scraper.pipeline import default_pipeline
from scraper.rate_limiter import RateLimiter
from scraper.scrapers import ApiScraper, HttpScraper

logger = logging.getLogger(__name__)


class Worker:
    """
    Scraper worker that processes jobs from Redis queue.

    Main responsibilities:
    1. Pop jobs from Redis queue
    2. Check rate limits
    3. Execute appropriate scraper
    4. Run pipeline
    5. Update job status
    6. Publish status updates via Redis pub/sub
    """

    def __init__(self):
        """Initialize worker."""
        self.redis_client: redis.Redis | None = None
        self.rate_limiter: RateLimiter | None = None
        self.running = False
        self.http_scraper = HttpScraper()
        self.api_scraper = ApiScraper()

    async def start(self) -> None:
        """Start worker and begin processing jobs."""
        logger.info("Starting scraper worker...")

        # Connect to Redis
        self.redis_client = redis.from_url(settings.redis_url, decode_responses=True)
        self.rate_limiter = RateLimiter(self.redis_client)

        # Connect to MongoDB
        await db.connect()

        # Set up signal handlers for graceful shutdown
        self._setup_signal_handlers()

        # Start processing loop
        self.running = True
        logger.info("Worker started successfully")

        try:
            await self._process_loop()
        except asyncio.CancelledError:
            logger.info("Worker processing cancelled")
        finally:
            await self.stop()

    async def stop(self) -> None:
        """Stop worker and clean up resources."""
        logger.info("Stopping worker...")
        self.running = False

        # Close scrapers
        await self.http_scraper.close()
        await self.api_scraper.close()

        # Close Redis connection
        if self.redis_client:
            await self.redis_client.close()

        # Close MongoDB connection
        await db.disconnect()

        logger.info("Worker stopped")

    def _setup_signal_handlers(self) -> None:
        """Set up handlers for graceful shutdown on SIGTERM/SIGINT."""
        loop = asyncio.get_event_loop()

        def handle_signal():
            logger.info("Received shutdown signal")
            self.running = False

        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, handle_signal)

    async def _process_loop(self) -> None:
        """Main processing loop - continuously fetch and process jobs."""
        logger.info(f"Entering processing loop (queue: {settings.redis_job_queue})")

        while self.running:
            try:
                # Blocking pop from job queue with timeout
                result = await self.redis_client.brpop(
                    settings.redis_job_queue, timeout=5
                )

                if not result:
                    # Timeout - no job available
                    continue

                queue_name, job_data = result
                logger.info(f"Received job from {queue_name}")

                # Parse job
                try:
                    job_dict = json.loads(job_data)
                    job = Job(**job_dict)
                except Exception as e:
                    logger.error(f"Failed to parse job: {e}", exc_info=True)
                    await self._send_to_dead_letter_queue(job_data, str(e))
                    continue

                # Process job
                await self._process_job(job)

            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.error(f"Error in processing loop: {e}", exc_info=True)
                await asyncio.sleep(1)  # Brief pause before retrying

    async def _process_job(self, job: Job) -> None:
        """
        Process a single scraping job.

        Args:
            job: Job to process
        """
        logger.info(f"Processing job {job.id}: {job.target_url}")

        try:
            # Update job status to RUNNING
            await self._update_job_status(job, JobStatus.RUNNING)

            # Check rate limit
            if self.rate_limiter:
                await self.rate_limiter.wait_if_needed(str(job.target_url))

            # Select appropriate scraper
            if job.scraper_type == ScraperType.HTTP:
                scraper = self.http_scraper
            elif job.scraper_type == ScraperType.API:
                scraper = self.api_scraper
            else:
                raise ValueError(f"Unknown scraper type: {job.scraper_type}")

            # Execute scrape
            result = await scraper.execute(job)

            # Process result through pipeline
            await default_pipeline.process(result, job)

            # Update job status to COMPLETED
            await self._update_job_status(job, JobStatus.COMPLETED)

            # Publish success status
            await self._publish_status(job, "completed", {"result_id": result.id})

            logger.info(f"Successfully completed job {job.id}")

        except Exception as e:
            logger.error(f"Error processing job {job.id}: {e}", exc_info=True)

            # Handle retry logic
            if job.retry_count < job.max_retries:
                await self._retry_job(job)
            else:
                await self._fail_job(job, str(e))

    async def _update_job_status(self, job: Job, status: JobStatus) -> None:
        """
        Update job status in MongoDB.

        Args:
            job: Job to update
            status: New status
        """
        try:
            await db.jobs.update_one(
                {"_id": job.id}, {"$set": {"status": status.value}}
            )
        except Exception as e:
            logger.error(f"Failed to update job status: {e}")

    async def _retry_job(self, job: Job) -> None:
        """
        Retry a failed job.

        Args:
            job: Job to retry
        """
        job.retry_count += 1
        job.status = JobStatus.RETRYING

        # Update in database
        await db.jobs.update_one(
            {"_id": job.id},
            {"$set": {"status": job.status.value, "retry_count": job.retry_count}},
        )

        # Calculate backoff delay
        delay = min(
            settings.worker_retry_delay_ms * (2 ** job.retry_count) / 1000,
            60,  # Max 60 seconds
        )

        logger.info(
            f"Retrying job {job.id} (attempt {job.retry_count}/{job.max_retries}) "
            f"after {delay:.1f}s"
        )

        # Wait before re-enqueueing
        await asyncio.sleep(delay)

        # Re-enqueue job
        await self.redis_client.lpush(
            settings.redis_job_queue, job.model_dump_json()
        )

        # Publish retry status
        await self._publish_status(
            job,
            "retrying",
            {"retry_count": job.retry_count, "max_retries": job.max_retries},
        )

    async def _fail_job(self, job: Job, error: str) -> None:
        """
        Mark job as failed after exhausting retries.

        Args:
            job: Job that failed
            error: Error message
        """
        logger.error(f"Job {job.id} failed after {job.retry_count} retries: {error}")

        # Update status
        await db.jobs.update_one(
            {"_id": job.id}, {"$set": {"status": JobStatus.FAILED.value}}
        )

        # Send to dead letter queue
        await self._send_to_dead_letter_queue(job.model_dump_json(), error)

        # Publish failure status
        await self._publish_status(job, "failed", {"error": error})

    async def _send_to_dead_letter_queue(self, job_data: str, error: str) -> None:
        """
        Send failed job to dead letter queue.

        Args:
            job_data: Serialized job data
            error: Error message
        """
        try:
            dead_letter_data = {
                "job": job_data,
                "error": error,
                "timestamp": asyncio.get_event_loop().time(),
            }

            await self.redis_client.lpush(
                settings.redis_dead_letter_queue, json.dumps(dead_letter_data)
            )

            logger.info("Sent job to dead letter queue")

        except Exception as e:
            logger.error(f"Failed to send to dead letter queue: {e}")

    async def _publish_status(
            self, job: Job, status: str, metadata: dict[str, Any] | None = None
    ) -> None:
        """
        Publish job status update via Redis pub/sub.

        Args:
            job: Job being processed
            status: Status string (running, completed, failed, retrying)
            metadata: Additional metadata
        """
        try:
            message = {
                "job_id": job.id,
                "status": status,
                "timestamp": asyncio.get_event_loop().time(),
                **(metadata or {}),
            }

            channel = f"scraper:status:{job.id}"
            await self.redis_client.publish(channel, json.dumps(message))

        except Exception as e:
            logger.error(f"Failed to publish status: {e}")


async def main():
    """Main entry point for worker."""
    # Set up logging
    logging.basicConfig(
        level=getattr(logging, settings.log_level),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    # Create and start worker
    worker = Worker()
    await worker.start()


if __name__ == "__main__":
    asyncio.run(main())
