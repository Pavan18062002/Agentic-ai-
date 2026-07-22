from __future__ import annotations

from services.session_store import (
    append_entry,
    get_store,
    load_session_store,
)
from graphs.assistant_graph import build_supervisor_graph

import mcp_server


_graph = None


def _get_graph():
    """
    Lazily create the LangGraph supervisor graph.

    The graph is created only once and reused for all queries.
    """
    global _graph

    if _graph is None:
        _graph = build_supervisor_graph()

    return _graph


def route_query(state: dict) -> dict:
    """
    Supervisor routing logic.

    Routes:
        rag     -> Engineering knowledge / best practices
        db      -> Project database questions
        memory  -> Session history questions
        FINISH  -> Conversation completion

    Ambiguous queries containing both knowledge and project-data
    signals are routed to RAG. This prioritizes engineering guidance
    when the user's main intent is asking for recommendations or
    best practices based on project context.
    """

    query = state["messages"][-1].strip()
    normalized = query.lower()

    # ---------------------------------------------------------
    # MEMORY ROUTING
    # ---------------------------------------------------------

    memory_triggers = [
        "what have i asked",
        "what have we asked",
        "recap",
        "what did i ask",
        "earlier",
        "prior queries",
        "session history",
        "so far",
    ]

    if any(trigger in normalized for trigger in memory_triggers):
        # User explicitly requests session history or a recap.
        state["route"] = "memory"
        return state

    # ---------------------------------------------------------
    # FINISH ROUTING
    # ---------------------------------------------------------

    finish_triggers = {
        "done",
        "thanks",
        "thank you",
        "that is all",
        "that's all",
        "finished",
        "finish",
        "exit",
    }

    if normalized.strip() in finish_triggers:
        # User is ending the conversation.
        state["route"] = "FINISH"
        return state

    # ---------------------------------------------------------
    # RAG / KNOWLEDGE SIGNALS
    # ---------------------------------------------------------

    knowledge_signals = [
        "best practice",
        "best practices",
        "methodology",
        "architecture",
        "architecture pattern",
        "architecture patterns",
        "microservices",
        "monolith",
        "trunk-based",
        "devops",
        "engineering concept",
        "engineering concepts",
        "design pattern",
        "design patterns",
    ]

    # ---------------------------------------------------------
    # DATABASE / PROJECT DATA SIGNALS
    # ---------------------------------------------------------

    data_signals = [
        "task",
        "tasks",
        "blocked",
        "incident",
        "incidents",
        "team",
        "team member",
        "team members",
        "story point",
        "story points",
        "sprint",
        "assigned",
        "project",
        "status",
    ]

    knowledge_score = sum(
        1
        for signal in knowledge_signals
        if signal in normalized
    )

    data_score = sum(
        1
        for signal in data_signals
        if signal in normalized
    )

    # ---------------------------------------------------------
    # AMBIGUOUS QUERY HANDLING
    # ---------------------------------------------------------
    # If the query contains both engineering-knowledge signals
    # and project-data signals, prioritize RAG.
    #
    # Example:
    # "Based on our conversation, are there DevOps best practices
    #  I should apply to the blocked tasks?"
    #
    # Contains:
    #   "DevOps", "best practices" -> RAG
    #   "blocked", "tasks"         -> DB
    #
    # The supervisor chooses RAG because the primary intent is
    # requesting engineering guidance.
    # ---------------------------------------------------------

    if knowledge_score > 0 and data_score > 0:
        # Ambiguous query contains both engineering and project-data signals.
        # Prefer the knowledge route for recommendations and best practices.
        state["route"] = "rag"

    elif knowledge_score > 0:
        # Query is primarily engineering/knowledge-focused.
        state["route"] = "rag"

    elif data_score > 0:
        # Query is primarily project-data-focused.
        state["route"] = "db"

    else:
        # No strong signal from the query: default to the knowledge route.
        state["route"] = "rag"

    return state


def execute_worker(state: dict) -> dict:
    """
    Execute the specialist worker selected by the supervisor.
    """

    route = state["route"]
    query = state["messages"][-1]
    thread_id = state["thread_id"]

    # ---------------------------------------------------------
    # FINISH
    # ---------------------------------------------------------

    if route == "FINISH":

        result = "Conversation complete. Thank you."

        worker_name = "finish"

        summary = "Conversation finished."

    # ---------------------------------------------------------
    # RAG WORKER
    # ---------------------------------------------------------

    elif route == "rag":

        result = mcp_server.rag_search(query)

        worker_name = "knowledge base"

        summary = "answered via knowledge base"

    # ---------------------------------------------------------
    # DATABASE WORKER
    # ---------------------------------------------------------

    elif route == "db":

        result = mcp_server.db_query(query)

        worker_name = "project database"

        summary = "answered via project database"

    # ---------------------------------------------------------
    # MEMORY WORKER
    # ---------------------------------------------------------

    elif route == "memory":

        # IMPORTANT:
        # Read history BEFORE adding the current memory query.
        # Therefore Query 3 correctly returns Query 1 and Query 2.
        result = mcp_server.get_session_history_tool(thread_id)

        worker_name = "memory"

        summary = "answered from memory"

    else:

        result = "Unable to determine the correct worker."

        worker_name = "unknown"

        summary = "routing failed"

    # Save worker result into LangGraph state
    state["worker_result"] = result

    # ---------------------------------------------------------
    # UPDATE SESSION HISTORY
    # ---------------------------------------------------------

    entry = {
        "turn": len(state.get("session_history", [])) + 1,
        "query": query,
        "worker": worker_name,
        "summary": summary,
    }

    # Persist to backing session store
    append_entry(thread_id, entry)

    # Update LangGraph state
    state.setdefault("session_history", [])
    state["session_history"].append(entry)

    return state


def handle_query(query: str, thread_id: str) -> dict:
    """
    Public helper used by the sample runner.

    Returns both:
        - selected supervisor route
        - specialist worker result
    """

    load_session_store()

    state = {
        "messages": [query],
        "route": "",
        "worker_result": "",
        "session_history": get_store(thread_id).copy(),
        "thread_id": thread_id,
    }

    output = _get_graph().invoke(
        state,
        config={
            "configurable": {
                "thread_id": thread_id
            }
        },
    )

    if isinstance(output, dict):

        return {
            "route": output.get(
                "route",
                "unknown",
            ),
            "result": output.get(
                "worker_result",
                "No response produced.",
            ),
        }

    return {
        "route": "unknown",
        "result": str(output),
    }