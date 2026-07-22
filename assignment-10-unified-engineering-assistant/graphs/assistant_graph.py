from __future__ import annotations

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph

from state import AssistantState


def build_supervisor_graph():
    """
    Build and compile the Unified Engineering Assistant graph.

    Flow:

        User Query
            |
            v
        route_query
            |
            v
        execute_worker
            |
            v
        END

    The route_query node decides between:

        rag
        db
        memory
        FINISH

    MemorySaver provides LangGraph checkpointing using the
    configured thread_id.
    """

    # Import inside function to prevent circular imports
    from nodes.supervisor import (
        route_query,
        execute_worker,
    )

    # ---------------------------------------------------------
    # CREATE STATE GRAPH
    # ---------------------------------------------------------

    builder = StateGraph(AssistantState)

    # ---------------------------------------------------------
    # ADD GRAPH NODES
    # ---------------------------------------------------------

    builder.add_node(
        "route_query",
        route_query,
    )

    builder.add_node(
        "execute_worker",
        execute_worker,
    )

    # ---------------------------------------------------------
    # DEFINE GRAPH FLOW
    # ---------------------------------------------------------

    builder.set_entry_point(
        "route_query"
    )

    builder.add_edge(
        "route_query",
        "execute_worker",
    )

    builder.set_finish_point(
        "execute_worker"
    )

    # ---------------------------------------------------------
    # MEMORY SAVER CHECKPOINTING
    # ---------------------------------------------------------

    checkpointer = MemorySaver()

    # ---------------------------------------------------------
    # COMPILE GRAPH
    # ---------------------------------------------------------

    graph = builder.compile(
        checkpointer=checkpointer
    )

    return graph