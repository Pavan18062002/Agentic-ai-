from __future__ import annotations

import json
import os

from pathlib import Path
from typing import Any, Dict, List


# ---------------------------------------------------------
# SESSION STORE CONFIGURATION
# ---------------------------------------------------------

MEMORY_DIR = os.getenv(
    "MEMORY_DIR",
    "langgraph_memory",
)

Path(MEMORY_DIR).mkdir(
    parents=True,
    exist_ok=True,
)

SESSION_STORE_FILE = (
    Path(MEMORY_DIR)
    / "session_store.json"
)


# ---------------------------------------------------------
# IN-MEMORY SESSION STORE
# ---------------------------------------------------------

_session_store: Dict[
    str,
    List[Dict[str, Any]],
] = {}


# ---------------------------------------------------------
# LOAD SESSION STORE
# ---------------------------------------------------------

def load_session_store() -> None:

    global _session_store

    try:

        if SESSION_STORE_FILE.exists():

            with open(
                SESSION_STORE_FILE,
                "r",
                encoding="utf-8",
            ) as file:

                loaded_data = json.load(
                    file
                )

                if isinstance(
                    loaded_data,
                    dict,
                ):

                    _session_store = (
                        loaded_data
                    )

    except Exception:

        _session_store = {}


# ---------------------------------------------------------
# SAVE SESSION STORE
# ---------------------------------------------------------

def save_session_store() -> None:

    try:

        with open(
            SESSION_STORE_FILE,
            "w",
            encoding="utf-8",
        ) as file:

            json.dump(
                _session_store,
                file,
                indent=2,
            )

    except Exception as exc:

        print(
            "Warning: Could not save "
            f"session store: {exc}"
        )


# ---------------------------------------------------------
# GET FORMATTED SESSION HISTORY
# ---------------------------------------------------------

def get_session_history(
    thread_id: str,
) -> str:

    history = _session_store.get(
        thread_id,
        [],
    )

    if not history:

        return (
            "No prior queries in this session"
        )

    lines = [
        (
            f"Session history "
            f"({len(history)} queries):"
        )
    ]

    for index, item in enumerate(
        history,
        start=1,
    ):

        query = item.get(
            "query",
            "Unknown query",
        )

        worker = item.get(
            "worker",
            "unknown worker",
        )

        if worker == "knowledge base":

            answer_source = (
                "answered via knowledge base"
            )

        elif worker == "project database":

            answer_source = (
                "answered via project database"
            )

        elif worker == "memory":

            answer_source = (
                "answered from memory"
            )

        elif worker == "finish":

            answer_source = (
                "conversation finished"
            )

        else:

            answer_source = (
                f"answered via {worker}"
            )

        lines.append(
            f"{index}. "
            f"{query} — "
            f"{answer_source}."
        )

    return "\n".join(
        lines
    )


# ---------------------------------------------------------
# GET RAW SESSION STORE
# ---------------------------------------------------------

def get_store(
    thread_id: str,
) -> List[Dict[str, Any]]:

    return _session_store.get(
        thread_id,
        [],
    )


# ---------------------------------------------------------
# APPEND SESSION ENTRY
# ---------------------------------------------------------

def append_entry(
    thread_id: str,
    entry: Dict[str, Any],
) -> None:

    if thread_id not in _session_store:

        _session_store[
            thread_id
        ] = []

    _session_store[
        thread_id
    ].append(
        entry
    )

    save_session_store()