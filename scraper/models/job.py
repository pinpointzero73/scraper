"""Job model - defines scraping job schema."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class ScraperType(str, Enum):
    """Type of scraper to use for the job."""

    HTTP = "http"
    API = "api"


class JobStatus(str, Enum):
    """Job execution status."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


class Job(BaseModel):
    """
    Scraping job definition.

    Defines what to scrape, how to scrape it, and how to extract data.
    """

    id: str | None = Field(default=None, alias="_id")
    target_url: HttpUrl = Field(..., description="URL to scrape")
    scraper_type: ScraperType = Field(
        default=ScraperType.HTTP, description="Type of scraper to use"
    )
    extractor_config: dict[str, Any] = Field(
        default_factory=dict, description="Extraction rules (selectors, paths)"
    )
    headers: dict[str, str] = Field(
        default_factory=dict, description="Custom HTTP headers"
    )
    method: str = Field(default="GET", description="HTTP method")
    payload: dict[str, Any] | None = Field(
        default=None, description="Request payload for POST/PUT"
    )
    schedule: str | None = Field(
        default=None, description="Cron expression for periodic scraping"
    )
    status: JobStatus = Field(default=JobStatus.PENDING)
    retry_count: int = Field(default=0, ge=0)
    max_retries: int = Field(default=3, ge=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Arbitrary metadata"
    )

    class Config:
        populate_by_name = True
        json_encoders = {datetime: lambda v: v.isoformat()}

    def to_mongo(self) -> dict[str, Any]:
        """Convert to MongoDB document format."""
        doc = self.model_dump(by_alias=True, exclude_none=True)
        # Convert HttpUrl to string for MongoDB
        doc["target_url"] = str(self.target_url)
        return doc

    @classmethod
    def from_mongo(cls, doc: dict[str, Any]) -> "Job":
        """Create Job instance from MongoDB document."""
        if "_id" in doc and "id" not in doc:
            doc["id"] = doc["_id"]
        return cls(**doc)
