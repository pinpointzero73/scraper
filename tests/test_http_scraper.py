"""Tests for HTTP scraper."""

import httpx
import pytest
from respx import MockRouter

from scraper.models import Job, ScraperType
from scraper.scrapers import HttpScraper


@pytest.fixture
async def scraper():
    """Create HTTP scraper instance."""
    scraper = HttpScraper()
    yield scraper
    await scraper.close()


@pytest.mark.asyncio
async def test_http_scraper_basic(scraper: HttpScraper, respx_mock: MockRouter):
    """Test basic HTTP scraping with CSS selectors."""
    # Mock HTML response
    html = """
    <html>
        <head><title>Test Page</title></head>
        <body>
            <h1 class="title">Hello World</h1>
            <p class="content">This is a test page.</p>
        </body>
    </html>
    """

    respx_mock.get("https://example.com/test").mock(
        return_value=httpx.Response(200, text=html)
    )

    # Create job
    job = Job(
        id="test-job-1",
        target_url="https://example.com/test",
        scraper_type=ScraperType.HTTP,
        extractor_config={
            "fields": {
                "title": {"selector": "h1.title", "type": "css"},
                "content": {"selector": "p.content", "type": "css"},
            }
        },
    )

    # Execute scrape
    result = await scraper.execute(job)

    # Verify result
    assert result.status.value == "success"
    assert result.data["title"] == "Hello World"
    assert result.data["content"] == "This is a test page."
    assert result.status_code == 200
    assert result.response_time_ms > 0


@pytest.mark.asyncio
async def test_http_scraper_multiple_elements(scraper: HttpScraper, respx_mock: MockRouter):
    """Test scraping multiple elements."""
    html = """
    <html>
        <body>
            <ul>
                <li class="item">Item 1</li>
                <li class="item">Item 2</li>
                <li class="item">Item 3</li>
            </ul>
        </body>
    </html>
    """

    respx_mock.get("https://example.com/list").mock(
        return_value=httpx.Response(200, text=html)
    )

    job = Job(
        id="test-job-2",
        target_url="https://example.com/list",
        scraper_type=ScraperType.HTTP,
        extractor_config={
            "fields": {
                "items": {
                    "selector": "li.item",
                    "type": "css",
                    "multiple": True,
                }
            }
        },
    )

    result = await scraper.execute(job)

    assert result.status.value == "success"
    assert len(result.data["items"]) == 3
    assert result.data["items"][0] == "Item 1"
    assert result.data["items"][2] == "Item 3"


@pytest.mark.asyncio
async def test_http_scraper_404_error(scraper: HttpScraper, respx_mock: MockRouter):
    """Test handling of HTTP 404 error."""
    respx_mock.get("https://example.com/notfound").mock(
        return_value=httpx.Response(404, text="Not Found")
    )

    job = Job(
        id="test-job-3",
        target_url="https://example.com/notfound",
        scraper_type=ScraperType.HTTP,
        extractor_config={"fields": {}},
    )

    result = await scraper.execute(job)

    assert result.status.value == "failed"
    assert result.status_code == 404
    assert "404" in result.error_message


@pytest.mark.asyncio
async def test_http_scraper_timeout(scraper: HttpScraper, respx_mock: MockRouter):
    """Test timeout handling."""
    respx_mock.get("https://example.com/slow").mock(side_effect=httpx.TimeoutException)

    job = Job(
        id="test-job-4",
        target_url="https://example.com/slow",
        scraper_type=ScraperType.HTTP,
        extractor_config={"fields": {}},
    )

    result = await scraper.execute(job)

    assert result.status.value == "failed"
    assert "timeout" in result.error_message.lower()
