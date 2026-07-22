from __future__ import annotations

from typing import Any
from typing_extensions import TypedDict

from langgraph import graph

from nodes.writer_nodes import delegation_node, discovery_node, writer_node


class WriterState(TypedDict, total=False):
    topic: str
    agent_card: dict[str, Any]
    task_id: str
    research_result: str
    article: str


def create_writer_graph() -> graph.CompiledStateGraph[WriterState, Any, Any, Any]:
    builder = graph.StateGraph(WriterState)
    builder.add_node(discovery_node)
    builder.add_node(delegation_node)
    builder.add_node(writer_node)
    builder.add_edge(graph.START, "discovery_node")
    builder.add_edge("discovery_node", "delegation_node")
    builder.add_edge("delegation_node", "writer_node")
    builder.set_finish_point("writer_node")
    return builder.compile()
