"""
XPath extractor using lxml.

Supports complex XPath queries for precise element targeting.
"""

import logging
from typing import Any

from bs4 import BeautifulSoup
from lxml import etree, html

from scraper.extractors.base import BaseExtractor

logger = logging.getLogger(__name__)


class XPathExtractor(BaseExtractor):
    """
    Extract data using XPath expressions.

    XPath is more powerful than CSS selectors for complex queries
    like "find the second paragraph after the h2 with class 'title'".
    """

    def extract(self, content: BeautifulSoup, config: dict[str, Any]) -> Any:
        """
        Extract data using XPath expression.

        Args:
            content: BeautifulSoup parsed HTML
            config: Field configuration

        Returns:
            Extracted value (str, list, or None)

        Example config:
            {
                "selector": "//div[@class='content']//p[1]",
                "attribute": "text",  # or attribute name
                "multiple": false
            }
        """
        selector = config.get("selector")
        if not selector:
            logger.warning("No XPath selector provided in config")
            return None

        attribute = config.get("attribute", "text")
        multiple = config.get("multiple", False)

        try:
            # Convert BeautifulSoup to lxml tree
            html_str = str(content)
            tree = html.fromstring(html_str)

            # Execute XPath query
            results = tree.xpath(selector)

            if not results:
                return None

            if multiple:
                # Extract from all matches
                return [self._extract_from_node(node, attribute) for node in results]
            else:
                # Extract from first match
                return self._extract_from_node(results[0], attribute)

        except etree.XPathEvalError as e:
            logger.error(f"Invalid XPath expression '{selector}': {e}")
            return None
        except Exception as e:
            logger.error(f"Error extracting with XPath '{selector}': {e}")
            return None

    def _extract_from_node(self, node: Any, attribute: str) -> Any:
        """
        Extract value from an lxml node.

        Args:
            node: lxml element or text node
            attribute: Attribute to extract ("text" or attribute name)

        Returns:
            Extracted value
        """
        # Handle text nodes (when XPath returns string directly)
        if isinstance(node, str):
            return self._normalize_text(node)

        # Handle element nodes
        if hasattr(node, "tag"):
            if attribute == "text":
                # Extract text content
                text = node.text_content()
                return self._normalize_text(text)
            else:
                # Extract attribute
                value = node.get(attribute)
                return self._normalize_text(value) if isinstance(value, str) else value

        return None
