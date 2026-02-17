"""
CSS selector extractor using BeautifulSoup.

Supports extracting text, attributes, and multiple elements.
"""

import logging
from typing import Any

from bs4 import BeautifulSoup, Tag

from scraper.extractors.base import BaseExtractor

logger = logging.getLogger(__name__)


class CssExtractor(BaseExtractor):
    """
    Extract data using CSS selectors.

    Supports:
    - Text extraction from elements
    - Attribute extraction (href, src, etc.)
    - Multiple element selection
    - Nested element extraction
    """

    def extract(self, content: BeautifulSoup, config: dict[str, Any]) -> Any:
        """
        Extract data using CSS selector.

        Args:
            content: BeautifulSoup parsed HTML
            config: Field configuration

        Returns:
            Extracted value (str, list, or None)

        Example config:
            {
                "selector": "h1.title",
                "attribute": "text",  # or "href", "src", etc.
                "multiple": false  # true to get all matches
            }
        """
        selector = config.get("selector")
        if not selector:
            logger.warning("No selector provided in config")
            return None

        attribute = config.get("attribute", "text")
        multiple = config.get("multiple", False)

        try:
            if multiple:
                # Extract from all matching elements
                elements = content.select(selector)
                return [self._extract_from_element(elem, attribute) for elem in elements]
            else:
                # Extract from first matching element
                element = content.select_one(selector)
                if element:
                    return self._extract_from_element(element, attribute)
                return None

        except Exception as e:
            logger.error(f"Error extracting with CSS selector '{selector}': {e}")
            return None

    def _extract_from_element(self, element: Tag, attribute: str) -> Any:
        """
        Extract value from a single element.

        Args:
            element: BeautifulSoup Tag object
            attribute: Attribute to extract ("text" or attribute name)

        Returns:
            Extracted value
        """
        if attribute == "text":
            # Extract text content
            text = element.get_text(strip=True)
            return self._normalize_text(text)
        else:
            # Extract attribute value
            value = element.get(attribute)
            if isinstance(value, str):
                return self._normalize_text(value)
            elif isinstance(value, list):
                # Some attributes can have multiple values
                return [self._normalize_text(v) if isinstance(v, str) else v for v in value]
            return value
