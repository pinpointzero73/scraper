"""
Base extractor interface.

All extractors must implement the extract() method.
"""

from abc import ABC, abstractmethod
from typing import Any


class BaseExtractor(ABC):
    """
    Abstract base class for all extractors.

    Extractors take parsed content (HTML, JSON, etc.) and a configuration,
    then extract specific data fields according to the config.
    """

    @abstractmethod
    def extract(self, content: Any, config: dict[str, Any]) -> Any:
        """
        Extract data from content using the provided configuration.

        Args:
            content: Parsed content (BeautifulSoup object, JSON dict, etc.)
            config: Extraction configuration for a single field

        Returns:
            Extracted value (can be string, list, dict, etc.)
        """
        pass

    def _normalize_text(self, text: str | None) -> str | None:
        """
        Normalize extracted text.

        - Strip leading/trailing whitespace
        - Collapse multiple spaces into one
        - Remove newlines and tabs

        Args:
            text: Raw text to normalize

        Returns:
            Normalized text or None if input was None
        """
        if text is None:
            return None

        # Strip whitespace, collapse multiple spaces
        normalized = " ".join(text.split())
        return normalized if normalized else None
