

"""
M2 - Three Specialist Worker Nodes
=====================================
Each worker:
  1. Connects to FastMCP server via MCP protocol ONLY
     (never imports mcp_server.py directly)
  2. Calls the appropriate tool(s)
  3. Returns a formatted result into state["sprint_results"]

Workers:
  sprint_builder_node    → calls add_task (x3-5)
  capacity_checker_node  → calls check_capacity + get_backlog
  risk_assessor_node     → calls get_backlog + get_risk_summary
"""

import json
import os
import re
from typing import Any

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

load_dotenv()

# ── Config ────────────────────────────────────────────────────────────────────
MCP_SERVER_URL: str = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8000/mcp")

_llm = ChatOpenAI(
    model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
    temperature=0.3,
)


# ── Shared MCP tool caller ────────────────────────────────────────────────────
async def _call_mcp_tool(
    tool_name: str,
    arguments: dict[str, Any] | None = None,
) -> str:
    """
    Open a fresh MCP client session, call one tool, return its text content.
    This is the ONLY way workers talk to the server — MCP protocol only.
    No direct imports from mcp_server.py ever.
    """
    arguments = arguments or {}
    print(f"  ↳ [MCP CALL] {tool_name}({arguments})")

    async with streamablehttp_client(MCP_SERVER_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)

    if result.content:
        text = result.content[0].text
        print(f"  ↳ [MCP RESP] {text[:120]}{'...' if len(text) > 120 else ''}")
        return text
    return "No response from MCP tool."


# ── Worker 1: Sprint Builder ──────────────────────────────────────────────────
async def sprint_builder_node(state: dict) -> dict:
    """
    M2 Worker 1 - Sprint Builder
    -----------------------------
    1. Extracts feature description from latest human message.
    2. Calls LLM to decompose feature into 3-5 tasks (JSON array).
    3. Calls add_task via MCP for each decomposed task.
    4. Returns: 'Created N tasks for [feature]: task1 (3 SP), ...'
    """
    messages = state.get("messages", [])
    feature = next(
        (m.content for m in reversed(messages) if m.type == "human"),
        "unspecified feature",
    )

    print(f"\n{'─' * 55}")
    print(f"[Sprint Builder] Feature: {feature}")
    print(f"{'─' * 55}")

    # Step 1 — Ask LLM to decompose feature into tasks
    decompose_prompt = f"""You are a senior engineering sprint planner.
Decompose the following feature into exactly 3-5 development tasks.

RULES:
- Reply ONLY with a raw JSON array — no prose, no markdown code fences.
- Schema: [{{"title": str, "assignee": str, "story_points": int}}]
- story_points must be Fibonacci: 1, 2, 3, 5, 8, or 13.
- Use realistic assignee names: Alice, Bob, Carol, Dave (or empty string).
- Titles should be concise action phrases (verb + noun).

Feature: {feature}"""

    response = await _llm.ainvoke(decompose_prompt)
    raw = response.content.strip()

    # Step 2 — Parse LLM output robustly
    try:
        cleaned = re.sub(r"```(?:json)?|```", "", raw).strip()
        tasks: list[dict] = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\[.*?\]", raw, re.DOTALL)
        try:
            tasks = json.loads(match.group()) if match else []
        except (json.JSONDecodeError, AttributeError):
            tasks = []

    if not tasks:
        error_msg = (
            f"[Sprint Builder] ERROR: Could not parse LLM output.\n"
            f"Raw response: {raw[:200]}"
        )
        print(error_msg)
        return {
            **state,
            "sprint_results": state.get("sprint_results", []) + [error_msg],
        }

    # Step 3 — Call add_task via MCP for each task (max 5)
    confirmations: list[str] = []
    for task in tasks[:5]:
        title = str(task.get("title", "Unnamed task")).strip()
        assignee = str(task.get("assignee", "")).strip()
        sp = int(task.get("story_points", 3))

        await _call_mcp_tool(
            "add_task",
            {
                "title": title,
                "assignee": assignee,
                "story_points": sp,
            },
        )
        confirmations.append(f"{title} ({sp} SP)")

    # Step 4 — Format result
    task_list = ", ".join(confirmations)
    result = f"Created {len(confirmations)} tasks for [{feature}]: {task_list}"
    print(f"[Sprint Builder] ✅ {result}\n")

    return {
        **state,
        "sprint_results": state.get("sprint_results", []) + [result],
        "worker_done": True,
    }



# ── Worker 2: Capacity Checker ────────────────────────────────────────────────
async def capacity_checker_node(state: dict) -> dict:
    """
    M2 Worker 2 - Capacity Checker
    --------------------------------
    1. Calls check_capacity via MCP.
    2. Calls get_backlog via MCP for intelligent recommendation.
    3. If over capacity: LLM picks one task to descope.
       If under capacity: returns 'Sprint has room for additional items.'
    4. Returns: '{capacity_status}\n{recommendation}'
    """
    velocity = int(os.getenv("DEFAULT_VELOCITY", "40"))

    print(f"\n{'─' * 55}")
    print(f"[Capacity Checker] Checking sprint capacity (velocity={velocity})")
    print(f"{'─' * 55}")

    # Step 1 — Check capacity via MCP
    capacity_str = await _call_mcp_tool(
        "check_capacity",
        {"velocity": velocity},
    )

    # Step 2 — Get backlog for context
    backlog_str = await _call_mcp_tool("get_backlog")

    # Step 3 — Build recommendation
    if "Over" in capacity_str:
        recommend_prompt = f"""Sprint capacity status: {capacity_str}

Current backlog:
{backlog_str}

Recommend ONE task to descope.
Selection criteria (in priority order):
  1. Highest story points
  2. Status is 'todo' (not in_progress or done)
  3. Lowest business criticality

Reply with EXACTLY this format and nothing else:
Recommend descoping [exact task title]"""

        rec = await _llm.ainvoke(recommend_prompt)
        recommendation = rec.content.strip()
    else:
        recommendation = "Sprint has room for additional items."

    result = f"{capacity_str}\n{recommendation}"
    print(f"[Capacity Checker] ✅ {result}\n")

    return {
        **state,
        "sprint_results": state.get("sprint_results", []) + [result],
        "worker_done": True,
    }



# ── Worker 3: Risk Assessor ───────────────────────────────────────────────────
async def risk_assessor_node(state: dict) -> dict:
    """
    M2 Worker 3 - Risk Assessor
    -----------------------------
    1. Calls get_backlog via MCP.
    2. Calls get_risk_summary via MCP.
    3. LLM identifies 2-3 specific named risks.
       Each risk: names the task + explains why + states consequence.
    4. Returns formatted risk assessment.
    """
    print(f"\n{'─' * 55}")
    print(f"[Risk Assessor] Fetching backlog and risk summary")
    print(f"{'─' * 55}")

    # Step 1 and 2 — Fetch both data sources via MCP
    backlog_str = await _call_mcp_tool("get_backlog")
    risk_str = await _call_mcp_tool("get_risk_summary")

    # Step 3 — LLM analysis
    risk_prompt = f"""You are a senior engineering manager doing a sprint risk review.
Using the backlog and risk summary below, identify EXACTLY 2-3 specific risks.

MANDATORY FORMAT for each risk (numbered list only, no intro text):
  N. Task: [exact task title] ([SP] SP) — [specific reason it is risky]; [concrete consequence]

RISK INDICATORS to look for:
  - Unassigned tasks (especially high SP ones)
  - External dependencies (vendors, third-party APIs)
  - Tasks that block multiple other tasks
  - High SP tasks still in 'todo' status
  - 'in_progress' tasks with medium or high risk

Backlog:
{backlog_str}

Risk Summary (medium + high tasks flagged):
{risk_str}

Provide ONLY the numbered risk list. No headers. No intro sentences."""

    response = await _llm.ainvoke(risk_prompt)
    risk_analysis = response.content.strip()

    result = f"Risk Assessment:\n{risk_analysis}"
    print(f"[Risk Assessor] ✅\n{result}\n")

    return {
        **state,
        "sprint_results": state.get("sprint_results", []) + [result],
        "worker_done": True,
    }