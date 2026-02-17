"""
HTTP scraper for HTML pages.

Uses BeautifulSoup for HTML parsing and delegates extraction to configured extractors.
"""

import logging
from typing import Any

import httpx
from bs4 import BeautifulSoup

from scraper.scrapers.base import BaseScraper

logger = logging.getLogger(__name__)


class HttpScraper(BaseScraper):
    """
    Scraper for HTML pages.

    Fetches HTML content and extracts data using CSS or XPath extractors.
    """

    async def extract(
            self, response: httpx.Response, config: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Extract data from HTML response.

        Args:
            response: HTTP response containing HTML
            config: Extractor configuration with field definitions

        Returns:
            Dictionary of extracted data

        Example config:
            {
                "fields": {
                    "title": {"selector": "h1.title", "type": "css"},
                    "price": {"selector": "//span[@class='price']", "type": "xpath"},
                    "items": {"selector": "div.item", "type": "css", "multiple": true}
                }
            }
        """
        # Parse HTML
        soup = BeautifulSoup(response.text, "lxml")
        extracted: dict[str, Any] = {}

        # Get field definitions
        fields = config.get("fields", {})

        # Import extractors here to avoid circular imports
        from scraper.extractors import CssExtractor, XPathExtractor

        css_extractor = CssExtractor()
        xpath_extractor = XPathExtractor()

        # Extract each field
        for field_name, field_config in fields.items():
            extractor_type = field_config.get("type", "css")

            try:
                if extractor_type == "css":
                    value = css_extractor.extract(soup, field_config)
                elif extractor_type == "xpath":
                    value = xpath_extractor.extract(soup, field_config)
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
