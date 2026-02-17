"""
Post-scrape processing pipeline.

Provides composable steps for cleaning, transforming, validating,
and storing scraped data.
"""

import logging
from typing import Any, Callable

from scraper.db import db
from scraper.models import Job, Result, ResultStatus

logger = logging.getLogger(__name__)


class Pipeline:
    """
    Composable pipeline for processing scrape results.

    Each pipeline step is a function that takes a result and returns
    a (possibly modified) result. Steps are executed in sequence.
    """

    def __init__(self, steps: list[Callable[[Result], Result]] | None = None):
        """
        Initialize pipeline with optional steps.

        Args:
            steps: List of pipeline step functions
        """
        self.steps = steps or []

    def add_step(self, step: Callable[[Result], Result]) -> "Pipeline":
        """
        Add a step to the pipeline.

        Args:
            step: Function that processes a Result

        Returns:
            Self for method chaining
        """
        self.steps.append(step)
        return self

    async def process(self, result: Result, job: Job) -> Result:
        """
        Execute all pipeline steps on the result.

        Args:
            result: Scrape result to process
            job: Original job (for context)

        Returns:
            Processed result
        """
        current_result = result

        for step in self.steps:
            try:
                current_result = step(current_result)
            except Exception as e:
                logger.error(f"Pipeline step {step.__name__} failed: {e}", exc_info=True)
                current_result.metadata["pipeline_errors"] = current_result.metadata.get(
                    "pipeline_errors", []
                ) + [f"{step.__name__}: {str(e)}"]

        # Store result in database
        await self._store_result(current_result)

        # Optionally detect changes (for monitoring use case)
        if job.schedule:
            await self._detect_changes(current_result, job)

        return current_result

    async def _store_result(self, result: Result) -> None:
        """
        Store result in MongoDB.

        Args:
            result: Result to store
        """
        try:
            doc = result.to_mongo()
            await db.results.insert_one(doc)
            logger.info(f"Stored result for job {result.job_id}")
        except Exception as e:
            logger.error(f"Failed to store result: {e}", exc_info=True)

    async def _detect_changes(self, result: Result, job: Job) -> None:
        """
        Detect changes compared to previous scrape (for monitoring).

        Args:
            result: Current result
            job: Job being executed
        """
        try:
            # Find most recent previous result for this job
            previous = await db.results.find_one(
                {"job_id": result.job_id}, sort=[("scraped_at", -1)]
            )

            if not previous or previous.get("_id") == result.id:
                # No previous result or same result
                return

            # Compare data
            prev_data = previous.get("data", {})
            curr_data = result.data

            if prev_data != curr_data:
                # Data changed - add metadata
                result.metadata["changed"] = True
                result.metadata["previous_scrape"] = previous.get("scraped_at")

                # TODO: Could implement more sophisticated change detection:
                # - Field-level diff
                # - Semantic comparison (e.g., price changes)
                # - Change magnitude threshold
                logger.info(f"Detected changes for job {job.id}")
            else:
                result.metadata["changed"] = False

        except Exception as e:
            logger.error(f"Change detection failed: {e}", exc_info=True)


# Built-in pipeline steps

def clean_step(result: Result) -> Result:
    """
    Clean extracted data.

    - Remove None values
    - Strip whitespace from strings
    - Normalize text
    """
    if result.status != ResultStatus.SUCCESS:
        return result

    cleaned_data = {}

    for key, value in result.data.items():
        cleaned_value = _clean_value(value)
        if cleaned_value is not None:
            cleaned_data[key] = cleaned_value

    result.data = cleaned_data
    return result


def _clean_value(value: Any) -> Any:
    """Recursively clean a value."""
    if value is None:
        return None

    if isinstance(value, str):
        # Strip whitespace
        stripped = value.strip()
        return stripped if stripped else None

    elif isinstance(value, list):
        # Clean list items
        cleaned = [_clean_value(item) for item in value]
        return [item for item in cleaned if item is not None]

    elif isinstance(value, dict):
        # Clean dict values
        cleaned = {k: _clean_value(v) for k, v in value.items()}
        return {k: v for k, v in cleaned.items() if v is not None}

    return value


def transform_step(result: Result) -> Result:
    """
    Transform data types.

    - Parse dates
    - Convert numeric strings to numbers
    - Normalize URLs

    This is a basic implementation - extend based on your data needs.
    """
    if result.status != ResultStatus.SUCCESS:
        return result

    # TODO: Implement transformations based on field types
    # For example:
    # - Convert "£19.99" to float 19.99
    # - Parse "2024-01-15" to datetime
    # - Normalize relative URLs to absolute

    return result


def validate_step(result: Result) -> Result:
    """
    Validate extracted data.

    - Check required fields are present
    - Verify data types
    - Enforce business rules

    This is a basic implementation - extend based on your validation needs.
    """
    if result.status != ResultStatus.SUCCESS:
        return result

    # Example: Check if any data was extracted
    if not result.data:
        result.status = ResultStatus.FAILED
        result.error_message = "No data extracted"
        return result

    # TODO: Add field-level validation based on job schema
    # For example:
    # - Required fields must be present
    # - Numeric fields must be numbers
    # - URLs must be valid

    return result


# Default pipeline with standard steps
default_pipeline = Pipeline(steps=[clean_step, transform_step, validate_step])
