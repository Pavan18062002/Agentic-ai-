from __future__ import annotations

import os
import sys

# Ensure the project root is importable from tests/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set API_KEY *before* main.py is imported so load_dotenv() cannot override it
os.environ.setdefault("API_KEY", "test-secret-key")

import pytest  # noqa: E402

import store  # noqa: E402  (imported after path setup)


@pytest.fixture(autouse=True)
def reset_note_store() -> None:
    """
    Auto-use fixture: wipe the in-memory store before every test so each
    test starts from a clean slate regardless of execution order.
    """
    store.reset()
    yield
    store.reset()
