from langgraph.graph import START, StateGraph

from nodes.escalation import pagerduty_node, remediation_node, root_cause_node
from state import IncidentState as BaseIncidentState


class IncidentState(BaseIncidentState):
    """TypedDict wrapper used by the escalation LangGraph."""
    pass


def build_escalation_graph() -> object:
    graph = StateGraph(IncidentState)
    graph.add_node("root_cause_node", root_cause_node)
    graph.add_node("remediation_node", remediation_node)
    graph.add_node("pagerduty_node", pagerduty_node)
    graph.add_edge(START, "root_cause_node")
    graph.add_edge("root_cause_node", "remediation_node")
    graph.add_edge("remediation_node", "pagerduty_node")
    graph.set_finish_point("pagerduty_node")
    return graph.compile(checkpointer=False)
