
"""
M1 - FastMCP Sprint Planning Server
=====================================
Run this FIRST before starting the agent graph:
    py mcp_server.py

Four tools exposed:
    get_backlog()
    add_task(title, assignee, story_points)
    check_capacity(velocity)
    get_risk_summary()
"""

import os
from dotenv import load_dotenv
from fastmcp import FastMCP

load_dotenv()

HOST = os.getenv("MCP_SERVER_HOST", "127.0.0.1")
PORT = int(os.getenv("MCP_SERVER_PORT", "8000"))

# ── FastMCP app ───────────────────────────────────────────────────────────────
mcp = FastMCP(
    name="Sprint Planning Server",
    instructions=(
        "Manages an in-memory sprint backlog for engineering teams. "
        "Provides tools to read tasks, add tasks, check capacity, "
        "and summarise risk."
    ),
)

# ── In-memory backlog (seed data so demos run immediately) ────────────────────
_backlog: list[dict] = [
    {
        "title": "Setup CI/CD pipeline",
        "assignee": "Alice",
        "story_points": 5,
        "status": "in_progress",
        "risk_level": "medium",
    },
    {
        "title": "DB migration",
        "assignee": "",
        "story_points": 8,
        "status": "todo",
        "risk_level": "high",
    },
    {
        "title": "User auth module",
        "assignee": "Bob",
        "story_points": 5,
        "status": "todo",
        "risk_level": "low",
    },
    {
        "title": "API rate limiting",
        "assignee": "Carol",
        "story_points": 3,
        "status": "done",
        "risk_level": "low",
    },
    {
        "title": "Frontend dashboard",
        "assignee": "Dave",
        "story_points": 8,
        "status": "todo",
        "risk_level": "medium",
    },
]


# ── Tool 1: get_backlog ───────────────────────────────────────────────────────
@mcp.tool()
def get_backlog() -> str:
    """
    Return all sprint tasks as a formatted readable list.
    Includes title, story_points, status, risk_level, and assignee.
    """
    if not _backlog:
        return "Backlog is empty."

    lines = ["=== Sprint Backlog ==="]
    for i, task in enumerate(_backlog, start=1):
        assignee = task["assignee"] if task["assignee"] else "Unassigned"
        lines.append(
            f"{i}. {task['title']} | {task['story_points']} SP | "
            f"Status: {task['status']} | Risk: {task['risk_level']} | "
            f"Assignee: {assignee}"
        )
    return "\n".join(lines)


# ── Tool 2: add_task ──────────────────────────────────────────────────────────
@mcp.tool()
def add_task(title: str, assignee: str, story_points: int) -> str:
    """
    Add a new task to the sprint backlog.

    New tasks always start with:
        status     = 'todo'
        risk_level = 'low'

    Args:
        title:        Short descriptive task title.
        assignee:     Team member name. Pass empty string if unassigned.
        story_points: Effort estimate (Fibonacci: 1,2,3,5,8,13).

    Returns:
        'Task added: {title} ({story_points} SP, assigned to {assignee})'
    """
    task = {
        "title": title,
        "assignee": assignee,
        "story_points": int(story_points),
        "status": "todo",
        "risk_level": "low",
    }
    _backlog.append(task)
    owner = assignee if assignee else "Unassigned"
    return f"Task added: {title} ({story_points} SP, assigned to {owner})"


# ── Tool 3: check_capacity ────────────────────────────────────────────────────
@mcp.tool()
def check_capacity(velocity: int = 40) -> str:
    """
    Sum story points of all non-done tasks and compare to sprint velocity.

    Args:
        velocity: Team's sprint velocity in story points (default: 40).

    Returns:
        'Sprint is at {total}/{velocity} SP. {Over/Under} capacity by {n} SP.'
    """
    total = sum(
        t["story_points"] for t in _backlog if t["status"] != "done"
    )
    diff = abs(total - velocity)
    direction = "Over" if total > velocity else "Under"
    return (
        f"Sprint is at {total}/{velocity} SP. "
        f"{direction} capacity by {diff} SP."
    )


# ── Tool 4: get_risk_summary ──────────────────────────────────────────────────
@mcp.tool()
def get_risk_summary() -> str:
    """
    Return tasks with risk_level 'medium' or 'high' as a numbered list.
    Includes title, story_points, assignee, and status for each task.

    Returns:
        Numbered list, or 'No medium or high risk tasks found.'
    """
    risky = [t for t in _backlog if t["risk_level"] in ("medium", "high")]
    if not risky:
        return "No medium or high risk tasks found."

    lines = ["=== Risk Summary (medium + high) ==="]
    for i, task in enumerate(risky, start=1):
        assignee = task["assignee"] if task["assignee"] else "Unassigned"
        lines.append(
            f"{i}. [{task['risk_level'].upper()}] {task['title']} "
            f"({task['story_points']} SP) — Assignee: {assignee} — "
            f"Status: {task['status']}"
        )
    return "\n".join(lines)


# ── M1 Verification helper ────────────────────────────────────────────────────
def _verify_tools_locally() -> None:
    """
    Quick smoke-test all 4 tools before the server starts.
    Output appears in terminal so you can confirm M1 is correct.
    """
    print("\n── M1 Local Tool Verification ──────────────────────────")
    print("\n[1] get_backlog:")
    print(get_backlog())

    print("\n[2] add_task:")
    print(add_task("Test task", "Alice", 3))

    print("\n[3] check_capacity:")
    print(check_capacity(40))

    print("\n[4] get_risk_summary:")
    print(get_risk_summary())

    print("\n── All 4 tools verified — starting server ───────────────\n")


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    _verify_tools_locally()
    print(f"FastMCP Sprint Planning Server")
    print(f"   URL  : http://{HOST}:{PORT}/mcp")
    print(f"   Tools: get_backlog | add_task | check_capacity | get_risk_summary")
    print(f"   Press Ctrl+C to stop.\n")
    mcp.run(transport="streamable-http", host=HOST, port=PORT)
