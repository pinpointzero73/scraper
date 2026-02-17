"""Scraper implementations."""

from scraper.scrapers.api_scraper import ApiScraper
from scraper.scrapers.base import BaseScraper
from scraper.scrapers.http_scraper import HttpScraper

__all__ = ["BaseScraper", "HttpScraper", "ApiScraper"]
