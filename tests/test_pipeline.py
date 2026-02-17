"""Tests for pipeline processing."""

from scraper.models import Result, ResultStatus
from scraper.pipeline import clean_step, validate_step, _clean_value


def test_clean_step_removes_none():
    """Test that clean step removes None values."""
    result = Result(
        job_id="test-job",
        data={"title": "Test", "description": None, "tags": ["tag1", None, "tag2"]},
        status=ResultStatus.SUCCESS,
    )

    cleaned = clean_step(result)

    assert "description" not in cleaned.data
    assert cleaned.data["tags"] == ["tag1", "tag2"]


def test_clean_step_strips_whitespace():
    """Test that clean step strips whitespace."""
    result = Result(
        job_id="test-job",
        data={"title": "  Test Title  ", "description": "\n\nTest\n\n"},
        status=ResultStatus.SUCCESS,
    )

    cleaned = clean_step(result)

    assert cleaned.data["title"] == "Test Title"
    assert cleaned.data["description"] == "Test"


def test_clean_value_nested():
    """Test cleaning nested structures."""
    value = {
        "name": "  Test  ",
        "items": [
            {"id": 1, "label": " Item 1 "},
            {"id": 2, "label": None},
        ],
        "empty": None,
    }

    cleaned = _clean_value(value)

    assert cleaned["name"] == "Test"
    assert len(cleaned["items"]) == 2
    assert cleaned["items"][0]["label"] == "Item 1"
    assert "label" not in cleaned["items"][1]
    assert "empty" not in cleaned


def test_validate_step_empty_data():
    """Test validation fails on empty data."""
    result = Result(
        job_id="test-job", data={}, status=ResultStatus.SUCCESS
    )

    validated = validate_step(result)

    assert validated.status == ResultStatus.FAILED
    assert "no data" in validated.error_message.lower()


def test_validate_step_with_data():
    """Test validation passes with data."""
    result = Result(
        job_id="test-job",
        data={"title": "Test", "content": "Content"},
        status=ResultStatus.SUCCESS,
    )

    validated = validate_step(result)

    assert validated.status == ResultStatus.SUCCESS


def test_validate_step_skips_failed_results():
    """Test that validation skips already-failed results."""
    result = Result(
        job_id="test-job",
        data={},
        status=ResultStatus.FAILED,
        error_message="Already failed",
    )

    validated = validate_step(result)

    assert validated.status == ResultStatus.FAILED
    assert validated.error_message == "Already failed"
