"""Result model - defines scraping result schema."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ResultStatus(str, Enum):
    """Result status."""

    SUCCESS = "success"
    PARTIAL = "partial"  # Some fields extracted, some failed
    FAILED = "failed"


class Result(BaseModel):
    """
    Scraping result.

    Stores extracted data, metadata, and performance metrics.
    """

    id: str | None = Field(default=None, alias="_id")
    job_id: str = Field(..., description="ID of the job that created this result")
    data: dict[str, Any] = Field(
        default_factory=dict, description="Extracted data"
    )
    raw_html: str | None = Field(
        default=None, description="Raw HTML response (if store_raw_html enabled)"
    )
    status: ResultStatus = Field(default=ResultStatus.SUCCESS)
    status_code: int | None = Field(default=None, description="HTTP status code")
    response_time_ms: int | None = Field(
        default=None, description="Response time in milliseconds"
    )
    error_message: str | None = Field(default=None, description="Error details")
    scraped_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    class Config:
        populate_by_name = True
        json_encoders = {datetime: lambda v: v.isoformat()}

    def to_mongo(self) -> dict[str, Any]:
        """Convert to MongoDB document format."""
        return self.model_dump(by_alias=True, exclude_none=True)

    @classmethod
    def from_mongo(cls, doc: dict[str, Any]) -> "Result":
        """Create Result instance from MongoDB document."""
        if "_id" in doc and "id" not in doc:
            doc["id"] = doc["_id"]
        return cls(**doc)
