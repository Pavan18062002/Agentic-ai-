"""
TestClient tests for the LLM Summariser & Classifier Service.

The LLM layer (get_summarise_response / get_classify_response) is mocked so
tests run without any network access or real OpenAI credentials.
"""
import json
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

_API_KEY = "test-api-key"          # matches os.environ["API_KEY"] set in conftest.py
_HEADERS = {"X-API-Key": _API_KEY}


# ---------------------------------------------------------------------------
# /health
# ---------------------------------------------------------------------------


def test_health_returns_200():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# Auth — both POST endpoints must return 401 when key is absent / wrong
# ---------------------------------------------------------------------------


def test_summarise_missing_key_returns_401():
    response = client.post("/summarise", json={"text": "Some text."})
    assert response.status_code == 401


def test_classify_missing_key_returns_401():
    response = client.post("/classify", json={"text": "Some text."})
    assert response.status_code == 401


def test_summarise_wrong_key_returns_401():
    response = client.post(
        "/summarise",
        json={"text": "Some text."},
        headers={"X-API-Key": "definitely-wrong"},
    )
    assert response.status_code == 401


def test_classify_wrong_key_returns_401():
    response = client.post(
        "/classify",
        json={"text": "Some text."},
        headers={"X-API-Key": "definitely-wrong"},
    )
    assert response.status_code == 401


# ---------------------------------------------------------------------------
# Validation — empty / missing text must return 422
# ---------------------------------------------------------------------------


def test_summarise_empty_text_returns_422():
    response = client.post("/summarise", json={"text": ""}, headers=_HEADERS)
    assert response.status_code == 422


def test_classify_empty_text_returns_422():
    response = client.post("/classify", json={"text": ""}, headers=_HEADERS)
    assert response.status_code == 422


def test_summarise_whitespace_only_returns_422():
    response = client.post("/summarise", json={"text": "   "}, headers=_HEADERS)
    assert response.status_code == 422


def test_summarise_missing_text_field_returns_422():
    response = client.post("/summarise", json={}, headers=_HEADERS)
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Mocked LLM — /summarise happy path
# ---------------------------------------------------------------------------


@patch("app.main.get_summarise_response")
def test_summarise_returns_correct_shape(mock_fn):
    mock_fn.return_value = {
        "summary": "AI is transforming industries. NLP enables human-like text processing. Companies are adopting these technologies rapidly.",
        "word_count": 18,
    }
    response = client.post(
        "/summarise",
        json={
            "text": (
                "Artificial intelligence is transforming industries across the globe. "
                "Natural language processing enables machines to read and generate text. "
                "Companies are adopting AI rapidly to improve efficiency."
            )
        },
        headers=_HEADERS,
    )
    assert response.status_code == 200
    data = response.json()
    assert "summary" in data
    assert "word_count" in data
    assert isinstance(data["summary"], str)
    assert isinstance(data["word_count"], int)
    assert len(data["summary"].split(".")) <= 4  # at most 3 real sentences


# ---------------------------------------------------------------------------
# Mocked LLM — /classify happy path
# ---------------------------------------------------------------------------


@patch("app.main.get_classify_response")
def test_classify_bug_report_returns_bug(mock_fn):
    mock_fn.return_value = {
        "category": "bug",
        "confidence": 0.97,
        "rationale": "The text describes a reproducible software defect causing crashes.",
    }
    response = client.post(
        "/classify",
        json={"text": "The app crashes every time I click the submit button."},
        headers=_HEADERS,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["category"] == "bug"
    assert 0.0 <= data["confidence"] <= 1.0
    assert isinstance(data["rationale"], str)


@patch("app.main.get_classify_response")
def test_classify_feature_request(mock_fn):
    mock_fn.return_value = {
        "category": "feature",
        "confidence": 0.88,
        "rationale": "The user is requesting a new capability (dark mode).",
    }
    response = client.post(
        "/classify",
        json={"text": "Please add dark mode to the application."},
        headers=_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["category"] == "feature"


@patch("app.main.get_classify_response")
def test_classify_question(mock_fn):
    mock_fn.return_value = {
        "category": "question",
        "confidence": 0.92,
        "rationale": "The text is asking how to perform an action.",
    }
    response = client.post(
        "/classify",
        json={"text": "How do I reset my password?"},
        headers=_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["category"] == "question"


@patch("app.main.get_classify_response")
def test_classify_feedback(mock_fn):
    mock_fn.return_value = {
        "category": "feedback",
        "confidence": 0.85,
        "rationale": "The text expresses a user opinion about the product.",
    }
    response = client.post(
        "/classify",
        json={"text": "The new UI is much cleaner, great job!"},
        headers=_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["category"] == "feedback"


# ---------------------------------------------------------------------------
# Failure / error handling
# ---------------------------------------------------------------------------


@patch("app.main.get_summarise_response")
def test_summarise_persistent_json_error_returns_502(mock_fn):
    mock_fn.side_effect = json.JSONDecodeError("Expecting value", "", 0)
    response = client.post(
        "/summarise",
        json={"text": "Some reasonable text."},
        headers=_HEADERS,
    )
    assert response.status_code == 502
    assert "JSON" in response.json()["detail"]


@patch("app.main.get_classify_response")
def test_classify_persistent_json_error_returns_502(mock_fn):
    mock_fn.side_effect = json.JSONDecodeError("Expecting value", "", 0)
    response = client.post(
        "/classify",
        json={"text": "Some reasonable text."},
        headers=_HEADERS,
    )
    assert response.status_code == 502


@patch("app.main.get_classify_response")
def test_classify_invalid_category_returns_502(mock_fn):
    """LLM returning a category outside the allowed set must yield 502, not 200."""
    mock_fn.return_value = {
        "category": "spam",          # not in the allowed set
        "confidence": 0.6,
        "rationale": "Some reason.",
    }
    response = client.post(
        "/classify",
        json={"text": "Some text."},
        headers=_HEADERS,
    )
    assert response.status_code == 502
    assert "spam" in response.json()["detail"]


@patch("app.main.get_summarise_response")
def test_summarise_llm_generic_error_returns_502(mock_fn):
    mock_fn.side_effect = RuntimeError("upstream timeout")
    response = client.post(
        "/summarise",
        json={"text": "Some text."},
        headers=_HEADERS,
    )
    assert response.status_code == 502
