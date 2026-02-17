"""Tests for data extractors."""

from bs4 import BeautifulSoup

from scraper.extractors import CssExtractor, XPathExtractor, JsonPathExtractor


def test_css_extractor_text():
    """Test CSS extractor for text content."""
    html = """
    <html>
        <body>
            <h1 class="title">Hello World</h1>
            <p id="content">Test content</p>
        </body>
    </html>
    """
    soup = BeautifulSoup(html, "lxml")
    extractor = CssExtractor()

    # Extract by class
    result = extractor.extract(soup, {"selector": "h1.title", "attribute": "text"})
    assert result == "Hello World"

    # Extract by id
    result = extractor.extract(soup, {"selector": "#content", "attribute": "text"})
    assert result == "Test content"


def test_css_extractor_attribute():
    """Test CSS extractor for attributes."""
    html = """
    <html>
        <body>
            <a href="https://example.com" class="link">Link</a>
            <img src="/image.jpg" alt="Image">
        </body>
    </html>
    """
    soup = BeautifulSoup(html, "lxml")
    extractor = CssExtractor()

    # Extract href
    result = extractor.extract(soup, {"selector": "a.link", "attribute": "href"})
    assert result == "https://example.com"

    # Extract src
    result = extractor.extract(soup, {"selector": "img", "attribute": "src"})
    assert result == "/image.jpg"


def test_css_extractor_multiple():
    """Test CSS extractor for multiple elements."""
    html = """
    <html>
        <body>
            <ul>
                <li>Item 1</li>
                <li>Item 2</li>
                <li>Item 3</li>
            </ul>
        </body>
    </html>
    """
    soup = BeautifulSoup(html, "lxml")
    extractor = CssExtractor()

    result = extractor.extract(
        soup, {"selector": "li", "attribute": "text", "multiple": True}
    )

    assert len(result) == 3
    assert result == ["Item 1", "Item 2", "Item 3"]


def test_xpath_extractor():
    """Test XPath extractor."""
    html = """
    <html>
        <body>
            <div class="content">
                <h1>Title</h1>
                <p>Paragraph</p>
            </div>
        </body>
    </html>
    """
    soup = BeautifulSoup(html, "lxml")
    extractor = XPathExtractor()

    # Extract h1 text
    result = extractor.extract(
        soup, {"selector": "//div[@class='content']/h1", "attribute": "text"}
    )
    assert result == "Title"

    # Extract p text
    result = extractor.extract(soup, {"selector": "//p", "attribute": "text"})
    assert result == "Paragraph"


def test_jsonpath_extractor_simple():
    """Test JSONPath extractor with simple paths."""
    data = {
        "name": "John",
        "age": 30,
        "address": {"city": "New York", "country": "USA"},
    }

    extractor = JsonPathExtractor()

    # Simple key access
    result = extractor.extract(data, {"selector": "name"})
    assert result == "John"

    # Nested access
    result = extractor.extract(data, {"selector": "address.city"})
    assert result == "New York"


def test_jsonpath_extractor_array():
    """Test JSONPath extractor with arrays."""
    data = {
        "items": [
            {"name": "Item 1", "price": 10},
            {"name": "Item 2", "price": 20},
            {"name": "Item 3", "price": 30},
        ]
    }

    extractor = JsonPathExtractor()

    # Array access by index
    result = extractor.extract(data, {"selector": "items[0].name"})
    assert result == "Item 1"

    # Get all items
    result = extractor.extract(data, {"selector": "items[*]"})
    assert len(result) == 3
    assert result[0]["name"] == "Item 1"


def test_jsonpath_extractor_wildcard():
    """Test JSONPath extractor with wildcard."""
    data = {"users": {"alice": {"age": 25}, "bob": {"age": 30}}}

    extractor = JsonPathExtractor()

    # Get all values (wildcard on dict)
    result = extractor.extract(data, {"selector": "users[*]"})
    assert len(result) == 2
