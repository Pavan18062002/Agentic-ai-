"""
TestClient tests for the Secured Notes API.

Each test is fully isolated: the autouse fixture in conftest.py resets the
in-memory store before and after every test.
"""

from __future__ import annotations

import os

from fastapi.testclient import TestClient

from main import app

# ---------------------------------------------------------------------------
# Shared test client and auth header
# ---------------------------------------------------------------------------

client = TestClient(app)

API_KEY: str = os.environ["API_KEY"]          # set by conftest before import
AUTH_HEADERS: dict[str, str] = {"X-API-Key": API_KEY}


# ---------------------------------------------------------------------------
# Test 1 — Authenticated create succeeds (201)
# ---------------------------------------------------------------------------


def test_create_note_authenticated_returns_201() -> None:
    """POST /notes with a valid key returns 201 and the full Note payload."""
    response = client.post(
        "/notes",
        json={"title": "Shopping list", "body": "Eggs, milk, bread"},
        headers=AUTH_HEADERS,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Shopping list"
    assert data["body"] == "Eggs, milk, bread"
    assert isinstance(data["id"], int)
    assert "created_at" in data


# ---------------------------------------------------------------------------
# Test 2 — Unauthenticated create is 401
# ---------------------------------------------------------------------------


def test_create_note_unauthenticated_returns_401() -> None:
    """POST /notes without a key, or with the wrong key, must return 401."""
    # Missing header entirely
    r_missing = client.post(
        "/notes",
        json={"title": "Note", "body": "Body"},
    )
    assert r_missing.status_code == 401

    # Wrong key
    r_wrong = client.post(
        "/notes",
        json={"title": "Note", "body": "Body"},
        headers={"X-API-Key": "totally-wrong-key"},
    )
    assert r_wrong.status_code == 401


# ---------------------------------------------------------------------------
# Test 3 — List pagination works correctly
# ---------------------------------------------------------------------------


def test_list_notes_pagination() -> None:
    """GET /notes?limit=N&offset=M returns the right slice, total, and shape."""
    # Seed 5 notes
    for i in range(5):
        client.post(
            "/notes",
            json={"title": f"Note {i}", "body": f"Body {i}"},
            headers=AUTH_HEADERS,
        )

    # --- page 1: first two items ---
    r1 = client.get("/notes?limit=2&offset=0")
    assert r1.status_code == 200
    page1 = r1.json()
    assert page1["total"] == 5
    assert page1["limit"] == 2
    assert page1["offset"] == 0
    assert len(page1["items"]) == 2

    # --- page 2: next two items; ids must not overlap with page 1 ---
    r2 = client.get("/notes?limit=2&offset=2")
    assert r2.status_code == 200
    page2 = r2.json()
    assert len(page2["items"]) == 2
    ids_page1 = {n["id"] for n in page1["items"]}
    ids_page2 = {n["id"] for n in page2["items"]}
    assert ids_page1.isdisjoint(ids_page2), "Pages must not share items"

    # --- page beyond end: zero items, total still correct ---
    r3 = client.get("/notes?limit=10&offset=100")
    assert r3.status_code == 200
    assert r3.json()["items"] == []
    assert r3.json()["total"] == 5


# ---------------------------------------------------------------------------
# Test 4 — GET missing note returns 404
# ---------------------------------------------------------------------------


def test_get_missing_note_returns_404() -> None:
    """GET /notes/{id} for a non-existent id must return 404."""
    response = client.get("/notes/99999")
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Test 5 — Delete works; subsequent GET returns 404
# ---------------------------------------------------------------------------


def test_delete_note_returns_204_then_404() -> None:
    """Authenticated DELETE removes the note; a subsequent GET returns 404."""
    # Create a note to delete
    create_r = client.post(
        "/notes",
        json={"title": "Temporary", "body": "Will be deleted"},
        headers=AUTH_HEADERS,
    )
    assert create_r.status_code == 201
    note_id: int = create_r.json()["id"]

    # Delete it — expect 204 No Content
    del_r = client.delete(f"/notes/{note_id}", headers=AUTH_HEADERS)
    assert del_r.status_code == 204
    assert del_r.content == b""  # no response body on 204

    # Confirm it's gone
    get_r = client.get(f"/notes/{note_id}")
    assert get_r.status_code == 404

    # Deleting a second time should also be 404
    del_r2 = client.delete(f"/notes/{note_id}", headers=AUTH_HEADERS)
    assert del_r2.status_code == 404


# ---------------------------------------------------------------------------
# Bonus — Validation: empty title or body returns 422
# ---------------------------------------------------------------------------


def test_create_note_empty_title_returns_422() -> None:
    """Pydantic min_length=1 must reject an empty title with 422."""
    response = client.post(
        "/notes",
        json={"title": "", "body": "Some body"},
        headers=AUTH_HEADERS,
    )
    assert response.status_code == 422


def test_create_note_missing_body_returns_422() -> None:
    """Missing required field 'body' must return 422."""
    response = client.post(
        "/notes",
        json={"title": "Title only"},
        headers=AUTH_HEADERS,
    )
    assert response.status_code == 422
