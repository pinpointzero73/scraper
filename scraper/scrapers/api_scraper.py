"""
API scraper for JSON endpoints.

Handles JSON API responses and extracts data using JSONPath expressions.
"""

import logging
from typing import Any

import httpx

from scraper.scrapers.base import BaseScraper

logger = logging.getLogger(__name__)


class ApiScraper(BaseScraper):
    """
    Scraper for JSON APIs.

    Fetches JSON responses and extracts data using JSONPath extractors.
    Supports authentication via headers (API keys, Bearer tokens).
    """

    async def extract(
            self, response: httpx.Response, config: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Extract data from JSON response.

        Args:
            response: HTTP response containing JSON
            config: Extractor configuration with field definitions

        Returns:
            Dictionary of extracted data

        Example config:
            {
                "fields": {
                    "items": {"selector": "$.data.items[*]", "type": "jsonpath"},
                    "total": {"selector": "$.meta.total", "type": "jsonpath"},
                    "next_page": {"selector": "$.links.next", "type": "jsonpath"}
                }
            }
        """
        try:
            # Parse JSON response
            json_data = response.json()
        except Exception as e:
            logger.error(f"Failed to parse JSON response: {e}")
            return {"error": "Invalid JSON response"}

        extracted: dict[str, Any] = {}

        # Get field definitions
        fields = config.get("fields", {})

        # Import extractor here to avoid circular imports
        from scraper.extractors import JsonPathExtractor

        jsonpath_extractor = JsonPathExtractor()

        # Extract each field
        for field_name, field_config in fields.items():
            extractor_type = field_config.get("type", "jsonpath")

            try:
                if extractor_type == "jsonpath":
                    value = jsonpath_extractor.extract(json_data, field_config)
                else:
                    logger.warning(
                        f"Unknown extractor type '{extractor_type}' for field '{field_name}'"
                    )
                    value = None

                extracted[field_name] = value

            except Exception as e:
                logger.error(
                    f"Error extracting field '{field_name}': {e}", exc_info=True
                )
                extracted[field_name] = None

        return extracted
