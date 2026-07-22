from langgraph.graph import StateGraph, START, END
from agent.state import AgentState
from agent.planner import planner_node
from agent.executor import executor_node
from agent.reviewer import reviewer_node


# ── Routing ───────────────────────────────────────────────────────────────────

def route_executor(state: AgentState) -> str:
    """
    Conditional routing after Executor.
    - More steps remaining  -> back to 'executor'
    - All steps done        -> forward to 'reviewer'
    """
    if state["current_step_idx"] < len(state["plan"]):
        return "executor"
    return "reviewer"


# ── Graph Builder ─────────────────────────────────────────────────────────────

def build_graph():
    """Builds and compiles the Feature Scoping Agent graph."""
    graph = StateGraph(AgentState)

    # All three nodes are now real
    graph.add_node("planner", planner_node)
    graph.add_node("executor", executor_node)
    graph.add_node("reviewer", reviewer_node)

    # Wire edges
    # Start the workflow by sending control to the planner node.
    graph.add_edge(START, "planner")
    # After planning, begin executing the first step in order.
    graph.add_edge("planner", "executor")
    # Conditional edge: loop back to executor while steps remain; otherwise move to reviewer.
    graph.add_conditional_edges(
        "executor",
        route_executor,
        {
            "executor": "executor",
            "reviewer": "reviewer",
        }
    )
    # Finish the workflow after the reviewer has completed its assessment.
    graph.add_edge("reviewer", END)

    return graph.compile()


# Compiled graph — imported by main.py
app = build_graph()
