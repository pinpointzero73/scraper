"""Data extractors for different content types."""

from scraper.extractors.base import BaseExtractor
from scraper.extractors.css import CssExtractor
from scraper.extractors.json_path import JsonPathExtractor
from scraper.extractors.xpath import XPathExtractor

__all__ = ["BaseExtractor", "CssExtractor", "XPathExtractor", "JsonPathExtractor"]
