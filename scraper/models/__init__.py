"""Data models for jobs and results."""

from scraper.models.job import Job, JobStatus, ScraperType
from scraper.models.result import Result, ResultStatus

__all__ = ["Job", "JobStatus", "ScraperType", "Result", "ResultStatus"]
