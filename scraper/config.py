"""
Configuration management using pydantic-settings.

Loads configuration from environment variables with validation and type coercion.
"""

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # MongoDB
    mongo_uri: str = Field(default="mongodb://localhost:27017")
    mongo_db_name: str = Field(default="scraper")

    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0")
    redis_job_queue: str = Field(default="scraper:jobs")
    redis_dead_letter_queue: str = Field(default="scraper:jobs:dead")

    # Worker
    worker_concurrency: int = Field(default=5, ge=1, le=100)
    worker_max_retries: int = Field(default=3, ge=0, le=10)
    worker_retry_delay_ms: int = Field(default=1000, ge=100)

    # Rate Limiting
    rate_limit_default_requests: int = Field(default=10, ge=1)
    rate_limit_default_window_seconds: int = Field(default=60, ge=1)

    # HTTP Client
    http_timeout_seconds: int = Field(default=30, ge=1, le=300)
    http_max_redirects: int = Field(default=5, ge=0, le=20)
    http_user_agent: str = Field(
        default="Mozilla/5.0 (compatible; ScraperBot/1.0)"
    )

    # Logging
    log_level: str = Field(default="INFO")
    log_format: str = Field(default="json")

    # Result Storage
    result_ttl_days: int = Field(default=30, ge=1)
    store_raw_html: bool = Field(default=False)

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Ensure log level is valid."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"log_level must be one of {valid_levels}")
        return v_upper

    @field_validator("log_format")
    @classmethod
    def validate_log_format(cls, v: str) -> str:
        """Ensure log format is valid."""
        valid_formats = {"json", "text"}
        v_lower = v.lower()
        if v_lower not in valid_formats:
            raise ValueError(f"log_format must be one of {valid_formats}")
        return v_lower


# Global settings instance
settings = Settings()
