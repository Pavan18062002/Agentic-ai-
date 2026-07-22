from __future__ import annotations

import re
import sqlite3
import uuid
from typing import Any, TypedDict

import numpy as np
from dotenv import load_dotenv
from fastmcp import FastMCP

from services.faiss_store import Document, FAISS
from services.session_store import (
    get_session_history,
    load_session_store,
    save_session_store,
)

load_dotenv()

FAISS_INDEX_PATH = "faiss_index"
DATABASE_PATH = "project_management.db"

mcp = FastMCP("Unified Engineering Assistant")


class SampleSessionResult(TypedDict):
    query: str
    route: str
    result: str


class SimpleEmbeddings:
    def __init__(self, dim: int = 128) -> None:
        self.dim = dim

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r"\w+", text.lower())

    def _embed_text(self, text: str) -> list[float]:
        vector = np.zeros(self.dim, dtype=float)

        for token in self._tokenize(text):
            index = abs(hash(token)) % self.dim
            vector[index] += 1.0

        norm = np.linalg.norm(vector)

        if norm <= 0.0:
            return vector.tolist()

        return (vector / norm).tolist()

    def embed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        return [
            self._embed_text(text)
            for text in texts
        ]

    def embed_query(
        self,
        text: str,
    ) -> list[float]:
        return self._embed_text(text)

    def __call__(
        self,
        text: str,
    ) -> list[float]:
        return self.embed_query(text)


def load_faiss_index() -> FAISS:
    embeddings = SimpleEmbeddings()

    return FAISS.load_local(
        FAISS_INDEX_PATH,
        embeddings,
    )


def format_rag_results(
    results: list[Document],
) -> str:
    if not results:
        return "No matching documents found."

    lines: list[str] = []

    for index, document in enumerate(
        results,
        start=1,
    ):
        title = document.metadata.get(
            "title",
            "unknown",
        )

        chunk = document.page_content.replace(
            "\n",
            " ",
        ).strip()

        lines.append(
            f"Result {index} "
            f"(Source: {title}): "
            f"{chunk}"
        )

    return "\n".join(lines)


@mcp.tool
def rag_search(
    query: str,
) -> str:
    """
    Search the FAISS knowledge base.

    Returns the top three matching chunks.
    """
    try:
        index = load_faiss_index()

        results = index.similarity_search(
            query,
            k=3,
        )

        return format_rag_results(results)

    except (OSError, RuntimeError, ValueError) as error:
        return (
            "FAISS search failed. "
            f"Error: {error}"
        )


@mcp.tool
def db_query(
    question: str,
) -> str:
    """
    Query project_management.db.

    Handles common project-data questions
    about blocked tasks and assignments.
    """
    normalized_question = question.lower()

    try:
        with sqlite3.connect(DATABASE_PATH) as connection:
            connection.row_factory = sqlite3.Row
            cursor = connection.cursor()

            if "blocked" in normalized_question:
                cursor.execute(
                    """
                    SELECT id, title, status, blocked
                    FROM tasks
                    WHERE blocked = 'yes'
                       OR status = 'blocked'
                    """
                )

                rows = cursor.fetchall()

                if not rows:
                    return "No blocked tasks found."

                lines: list[str] = []

                for row in rows:
                    lines.append(
                        f"{row['id']}: "
                        f"{row['title']} "
                        f"(status={row['status']})"
                    )

                return (
                    "Blocked tasks:\n"
                    + "\n".join(lines)
                )

            if (
                "who" in normalized_question
                and "assigned" in normalized_question
            ):
                cursor.execute(
                    """
                    SELECT
                        tm.name,
                        COUNT(t.id) AS task_count
                    FROM team_members tm
                    LEFT JOIN tasks t
                        ON t.assignee_id = tm.id
                    GROUP BY tm.id, tm.name
                    ORDER BY task_count DESC
                    """
                )

                rows = cursor.fetchall()

                if not rows:
                    return (
                        "No assignment data found."
                    )

                lines: list[str] = []

                for row in rows:
                    lines.append(
                        f"{row['name']}: "
                        f"{row['task_count']} tasks"
                    )

                return (
                    "Assignments:\n"
                    + "\n".join(lines)
                )

            cursor.execute(
                """
                SELECT id, title, status
                FROM tasks
                WHERE title LIKE ?
                """,
                (
                    f"%{question}%",
                ),
            )

            rows = cursor.fetchall()

            if rows:
                lines: list[str] = []

                for row in rows:
                    lines.append(
                        f"{row['id']}: "
                        f"{row['title']} "
                        f"(status={row['status']})"
                    )

                return (
                    "Matches:\n"
                    + "\n".join(lines)
                )

            return (
                "I'm not sure how to answer "
                "that database question. "
                "Try a more specific "
                "project-data query."
            )

    except sqlite3.Error as error:
        return (
            "Database query failed. "
            f"Error: {error}"
        )


@mcp.tool
def get_session_history_tool(
    thread_id: str,
) -> str:
    """
    Return the formatted session history
    for the supplied thread ID.
    """
    return get_session_history(thread_id)


def run_server(
    host: str = "127.0.0.1",
    port: int = 8000,
) -> None:
    """
    Start the FastMCP server.
    """
    print(
        "Starting FastMCP server "
        f"on http://{host}:{port}"
    )

    mcp.run(
        host=host,
        port=port,
    )


def run_sample_session(
    thread_id: str | None = None,
) -> list[dict[str, Any]]:
    """
    Run the required four-query
    Assignment 10 test session.

    The same thread ID is used for
    all four queries.
    """
    if thread_id is None:
        thread_id = (
            "capstone-thread-"
            f"{uuid.uuid4().hex}"
        )

    load_session_store()

    queries = [
        (
            "What is the difference between "
            "microservices and a monolith?"
        ),
        (
            "Which of our tasks are "
            "currently blocked?"
        ),
        (
            "What have I asked you so far?"
        ),
        (
            "Based on our conversation, "
            "are there DevOps best practices "
            "I should apply to the "
            "blocked tasks?"
        ),
    ]

    results: list[SampleSessionResult] = []

    from nodes.supervisor import handle_query

    for query in queries:
        response = handle_query(
            query,
            thread_id,
        )

        if isinstance(response, dict):
            route = response.get(
                "route",
                "unknown",
            )

            result = response.get(
                "result",
                response.get(
                    "worker_result",
                    "",
                ),
            )

        else:
            route = "unknown"
            result = str(response)

        results.append(
            {
                "query": query,
                "route": route,
                "result": result,
            }
        )

    save_session_store()

    return results


if __name__ == "__main__":
    run_server()
