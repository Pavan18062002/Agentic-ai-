from langgraph.graph import StateGraph, END
from src.state import GraphState
from src.nodes import retrieve, check_relevance, generate, handle_no_relevant_docs


# ── Conditional Edge Function ─────────────────────────────────
def route_by_relevance(state: GraphState) -> str:
    """
    After check_relevance node:
      - is_relevant = True  → go to 'generate'
      - is_relevant = False → go to 'handle_no_relevant_docs'
    """
    if state.get("is_relevant"):
        print("   ✅ Routing → generate")
        return "generate"
    else:
        print("   ⚠️  Routing → handle_no_relevant_docs")
        return "handle_no_relevant_docs"


# ── Build The Graph ───────────────────────────────────────────
def build_graph():
    """Assemble and compile the full LangGraph QA pipeline."""

    graph = StateGraph(GraphState)

    # Register nodes
    graph.add_node("retrieve",                retrieve)
    graph.add_node("check_relevance",         check_relevance)
    graph.add_node("generate",                generate)
    graph.add_node("handle_no_relevant_docs", handle_no_relevant_docs)

    # Define edges (flow)
    graph.set_entry_point("retrieve")
    graph.add_edge("retrieve", "check_relevance")

    # Conditional routing after relevance check
    graph.add_conditional_edges(
        "check_relevance",
        route_by_relevance,
        {
            "generate":                "generate",
            "handle_no_relevant_docs": "handle_no_relevant_docs"
        }
    )

    # Both terminal nodes lead to END
    graph.add_edge("generate",                END)
    graph.add_edge("handle_no_relevant_docs", END)

    return graph.compile()


# ── Compiled Graph Instance ───────────────────────────────────
qa_graph = build_graph()
