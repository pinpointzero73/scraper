"""
JSONPath extractor for API responses.

Uses simple dot notation for JSON path traversal.
For complex queries, consider integrating jsonpath-ng library.
"""

import logging
from typing import Any

from scraper.extractors.base import BaseExtractor

logger = logging.getLogger(__name__)


class JsonPathExtractor(BaseExtractor):
    """
    Extract data from JSON using path expressions.

    Supports simple dot notation: "data.items[0].name"
    For more complex queries, this can be extended with jsonpath-ng.
    """

    def extract(self, content: dict[str, Any], config: dict[str, Any]) -> Any:
        """
        Extract data using JSON path.

        Args:
            content: Parsed JSON data (dict or list)
            config: Field configuration

        Returns:
            Extracted value (any JSON-serializable type)

        Example config:
            {
                "selector": "data.items",  # Simple path
                "type": "jsonpath"
            }

        Supported path syntax:
            - "key" - access object key
            - "key.nested" - nested access
            - "items[0]" - array index access
            - "items[*]" - all array elements (returns list)
        """
        selector = config.get("selector", "")
        if not selector:
            logger.warning("No selector provided in JSON path config")
            return None

        try:
            # TODO: Implement JSON path traversal logic here
            # This is where your domain knowledge matters most!
            #
            # The path syntax determines how flexible job definitions will be.
            # Consider:
            # - Should we support wildcards (items[*])?
            # - Should we support filtering (items[?(@.price > 10)])?
            # - Should we support recursive descent (..author)?
            #
            # For now, implement basic dot notation and array indexing.
            # You can extend this later with jsonpath-ng for advanced queries.

            result = self._traverse_path(content, selector)
            return result

        except Exception as e:
            logger.error(f"Error extracting JSON path '{selector}': {e}")
            return None

    def _traverse_path(self, data: Any, path: str) -> Any:
        """
        Traverse JSON structure using dot notation.

        Args:
            data: JSON data structure
            path: Path string (e.g., "data.items[0].name")

        Returns:
            Value at path or None if path doesn't exist
        """
        if not path:
            return data

        # Split path into segments
        current = data

        # Simple implementation - can be extended
        parts = self._parse_path(path)

        for part in parts:
            if current is None:
                return None

            if isinstance(part, int):
                # Array index access
                if isinstance(current, list):
                    try:
                        current = current[part]
                    except IndexError:
                        return None
                else:
                    return None

            elif part == "*":
                # Wildcard - return all elements
                if isinstance(current, list):
                    return current
                elif isinstance(current, dict):
                    return list(current.values())
                else:
                    return None

            else:
                # Object key access
                if isinstance(current, dict):
                    current = current.get(part)
                else:
                    return None

        return current

    def _parse_path(self, path: str) -> list[str | int]:
        """
        Parse path string into segments.

        Args:
            path: Path string (e.g., "data.items[0].name")

        Returns:
            List of path segments (strings and integers)

        Example:
            "data.items[0].name" -> ["data", "items", 0, "name"]
            "items[*]" -> ["items", "*"]
        """
        segments: list[str | int] = []
        current = ""

        i = 0
        while i < len(path):
            char = path[i]

            if char == ".":
                # End of segment
                if current:
                    segments.append(current)
                    current = ""
                i += 1

            elif char == "[":
                # Start of array index
                if current:
                    segments.append(current)
                    current = ""

                # Find closing bracket
                end = path.find("]", i)
                if end == -1:
                    raise ValueError(f"Unclosed bracket in path: {path}")

                # Extract index or wildcard
                index_str = path[i + 1: end]
                if index_str == "*":
                    segments.append("*")
                else:
                    try:
                        segments.append(int(index_str))
                    except ValueError:
                        raise ValueError(f"Invalid array index: {index_str}")

                i = end + 1

            else:
                current += char
                i += 1

        # Add remaining segment
        if current:
            segments.append(current)

        return segments
