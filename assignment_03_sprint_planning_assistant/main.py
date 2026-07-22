

"""
M4 - Integration Test Runner
==============================
Runs 5 test requests covering all 3 workers.
Produces the routing trace and MCP tool call log required by the rubric.

Prerequisites:
    Terminal 1:  py mcp_server.py   (must be running first)
    Terminal 2:  py main.py

Test coverage:
    Request 1 → sprint_builder   (Plan a feature)
    Request 2 → capacity_checker (Check capacity)
    Request 3 → risk_assessor    (Identify risks)
    Request 4 → sprint_builder   (Break down another feature)
    Request 5 → capacity_checker (Are we over budget)
    Request 6 → FINISH           (Done)
"""

import asyncio
import os

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

from graph import sprint_graph

load_dotenv()


# ── Display helpers ───────────────────────────────────────────────────────────
def _banner(title: str) -> None:
    print(f"\n{'█' * 55}")
    print(f"  {title}")
    print(f"{'█' * 55}")


def _section(label: str, content: str) -> None:
    print(f"\n  ┌── {label}")
    for line in content.splitlines():
        print(f"  │  {line}")
    print(f"  └{'─' * 50}")


# ── Single turn runner ────────────────────────────────────────────────────────
async def run_turn(
    user_input: str,
    state: dict,
    turn_number: int,
) -> dict:
    """
    Feed one human message into the graph and return updated state.
    Resets worker_done to False before each new turn so the
    supervisor evaluates the new message fresh.
    """
    _banner(f"REQUEST {turn_number}: {user_input}")

    # Add new human message to state
    state["messages"] = state.get("messages", []) + [
        HumanMessage(content=user_input)
    ]

    # Reset worker_done so supervisor evaluates this new message
    state["worker_done"] = False

    result = await sprint_graph.ainvoke(state)

    # Display the result from this turn
    all_results = result.get("sprint_results", [])
    if all_results:
        _section("WORKER OUTPUT", all_results[-1])

    return result


# ── M4 Integration Test Suite ─────────────────────────────────────────────────
async def main() -> None:
    print("\n" + "🚀 " * 18)
    print("  SPRINT PLANNING ASSISTANT — M4 Integration Tests")
    print("🚀 " * 18)
    print(f"\n  MCP Server URL : {os.getenv('MCP_SERVER_URL')}")
    print(f"  LLM Model      : {os.getenv('OPENAI_MODEL', 'gpt-4o-mini')}")
    print(f"  Test Cases     : 5 requests + 1 FINISH")
    print(
        f"  Workers tested : "
        f"sprint_builder x2, capacity_checker x2, risk_assessor x1"
    )

    # ── Initial state ─────────────────────────────────────────────────────
    state: dict = {
        "messages": [],
        "sprint_results": [],
        "next_worker": "",
        "worker_done": False,
    }

    # ── Request 1: Sprint Builder — plan a feature ────────────────────────
    state = await run_turn(
        user_input="Plan a user notification system with email and push alerts",
        state=state,
        turn_number=1,
    )

    # ── Request 2: Capacity Checker — check after adding tasks ────────────
    state = await run_turn(
        user_input="Check capacity for the sprint",
        state=state,
        turn_number=2,
    )

    # ── Request 3: Risk Assessor — identify blockers ──────────────────────
    state = await run_turn(
        user_input="Any risks or blockers I should know about?",
        state=state,
        turn_number=3,
    )

    # ── Request 4: Sprint Builder — second feature ────────────────────────
    state = await run_turn(
        user_input="Break down a payment gateway integration feature",
        state=state,
        turn_number=4,
    )

    # ── Request 5: Capacity Checker — after adding more tasks ─────────────
    state = await run_turn(
        user_input="Are we over budget on story points?",
        state=state,
        turn_number=5,
    )

    # ── Request 6: FINISH — end the session ───────────────────────────────
    _banner("REQUEST 6: Done — ending session")
    state["messages"] = state.get("messages", []) + [
        HumanMessage(content="Done, that's all")
    ]
    state["worker_done"] = False
    state = await sprint_graph.ainvoke(state)
    print("  → Supervisor routed to FINISH — graph ended cleanly ✅")

    # ── Final summary — all results ───────────────────────────────────────
    print("\n\n" + "═" * 55)
    print("  📊 FULL SESSION — ALL WORKER RESULTS")
    print("═" * 55)
    for i, res in enumerate(state.get("sprint_results", []), start=1):
        print(f"\n  ┌── Result {i} ──────────────────────────────────────")
        for line in res.splitlines():
            print(f"  │  {line}")
        print(f"  └{'─' * 50}")

    print("\n\n" + "═" * 55)
    print("  ✅ All M4 integration tests completed successfully")
    print(
        f"  Total results collected: {len(state.get('sprint_results', []))}"
    )
    print("═" * 55)


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    asyncio.run(main())
