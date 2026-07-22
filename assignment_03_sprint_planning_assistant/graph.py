

"""
M3 - LangGraph StateGraph Assembly
=====================================
Wires Supervisor + 3 Workers into a looping graph.

Loop structure:
    START → supervisor
    supervisor → sprint_builder   (conditional)
    supervisor → capacity_checker (conditional)
    supervisor → risk_assessor    (conditional)
    supervisor → END              (on FINISH)
    sprint_builder   → supervisor (loop back)
    capacity_checker → supervisor (loop back)
    risk_assessor    → supervisor (loop back)

Key design decisions:
    - SprintState typed dict keeps all state in one place
    - add_messages annotation handles message appending automatically
    - next_worker written by supervisor, read by conditional edge
    - sprint_results accumulates all worker outputs across the session
    - worker_done flag tells supervisor a worker just finished → route FINISH
"""

from typing import Annotated

from langchain_core.messages import BaseMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict

from supervisor import route_after_supervisor, supervisor_node
from workers import (
    capacity_checker_node,
    risk_assessor_node,
    sprint_builder_node,
)


# ── Shared state schema ───────────────────────────────────────────────────────
class SprintState(TypedDict):
    """
    Shared state passed between ALL nodes in the graph.

    messages:       Full conversation history.
                    add_messages annotation means LangGraph automatically
                    appends new messages rather than replacing the list.

    next_worker:    Routing decision written by supervisor_node.
                    Read by route_after_supervisor conditional edge.
                    Values: sprint_builder | capacity_checker |
                            risk_assessor | FINISH

    sprint_results: Accumulated worker outputs across the full session.
                    Each worker appends its result to this list.

    worker_done:    Flag set to True by a worker after it completes.
                    Supervisor reads this — if True, routes to FINISH.
                    Prevents infinite supervisor → worker → supervisor loop.
    """

    messages: Annotated[list[BaseMessage], add_messages]
    next_worker: str
    sprint_results: list[str]
    worker_done: bool


# ── Graph builder ─────────────────────────────────────────────────────────────
def build_graph() -> StateGraph:
    """
    Constructs and compiles the LangGraph StateGraph.
    Called once at module level — reuse the compiled graph.
    """
    builder = StateGraph(SprintState)

    # ── Add all nodes ─────────────────────────────────────────────────────
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("sprint_builder", sprint_builder_node)
    builder.add_node("capacity_checker", capacity_checker_node)
    builder.add_node("risk_assessor", risk_assessor_node)

    # ── Entry point — always start at supervisor ──────────────────────────
    builder.add_edge(START, "supervisor")

    # ── Supervisor routes conditionally to workers or END ─────────────────
    builder.add_conditional_edges(
        "supervisor",
        route_after_supervisor,
        {
            "sprint_builder":   "sprint_builder",
            "capacity_checker": "capacity_checker",
            "risk_assessor":    "risk_assessor",
            "FINISH":           END,
        },
    )

    # ── Workers loop back to supervisor after completing ──────────────────
    builder.add_edge("sprint_builder",   "supervisor")
    builder.add_edge("capacity_checker", "supervisor")
    builder.add_edge("risk_assessor",    "supervisor")

    return builder.compile()


# ── Singleton compiled graph ──────────────────────────────────────────────────
sprint_graph = build_graph()


# ── Quick self-test when run directly ────────────────────────────────────────
if __name__ == "__main__":
    import asyncio
    from langchain_core.messages import HumanMessage

    async def test():
        print("\n── Graph Smoke Test ─────────────────────────────────")

        # Test 1 — check all nodes compiled correctly
        print("\n[1] Checking graph nodes...")
        nodes = list(sprint_graph.nodes.keys())
        expected = [
            "supervisor",
            "sprint_builder",
            "capacity_checker",
            "risk_assessor",
        ]
        for node in expected:
            status = "✅" if node in nodes else "❌ MISSING"
            print(f"    {node}: {status}")

        # Test 2 — run one full turn through the graph
        print("\n[2] Running one turn — 'Check capacity for the sprint'")
        state = {
            "messages": [HumanMessage(content="Check capacity for the sprint")],
            "next_worker": "",
            "sprint_results": [],
            "worker_done": False,
        }
        result = await sprint_graph.ainvoke(state)
        print(f"\n    sprint_results count : {len(result.get('sprint_results', []))}")
        if result.get("sprint_results"):
            print(f"    Worker output:")
            for line in result["sprint_results"][-1].splitlines():
                print(f"        {line}")

        # Test 3 — confirm FINISH ends the graph cleanly
        print("\n[3] Testing FINISH condition...")
        finish_state = {
            "messages": [HumanMessage(content="Done")],
            "next_worker": "",
            "sprint_results": [],
            "worker_done": False,
        }
        finish_result = await sprint_graph.ainvoke(finish_state)
        print(
            f"    FINISH ends cleanly  : ✅"
            if finish_result is not None
            else "    FINISH ends cleanly  : ❌"
        )

        print("\n── Smoke test complete ───────────────────────────────\n")

    asyncio.run(test())
