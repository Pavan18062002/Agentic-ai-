from langgraph.checkpoint.memory import MemorySaver
from langgraph.config import get_config
from langgraph.graph import START, StateGraph
from langgraph.types import Command

from graphs.escalation_graph import build_escalation_graph
from nodes.classifier import classifier_node
from nodes.log import log_node
from nodes.notification import notification_node
from nodes.response import response_node
from state import IncidentState as BaseIncidentState


class IncidentState(BaseIncidentState):
    """TypedDict wrapper used by the main LangGraph."""
    pass


def escalation_handler_node(compiled_escalation):
    def node(state: IncidentState, runtime: object) -> Command:
        escalation_state = {
            "incident": state["incident"],
            "pagerduty_counter": state.get("pagerduty_counter", 0),
        }
        config = get_config()
        result = compiled_escalation.invoke(escalation_state, config=config)
        return Command(
            update={
                "root_cause": result.get("root_cause"),
                "remediation_steps": result.get("remediation_steps"),
                "pagerduty_alert": result.get("pagerduty_alert"),
                "pagerduty_counter": result.get("pagerduty_counter", state.get("pagerduty_counter", 0)),
            },
            goto="notification_node",
        )

    return node


def build_main_app() -> object:
    compiled_escalation = build_escalation_graph()
    graph = StateGraph(IncidentState)
    graph.add_node("classifier_node", classifier_node)
    graph.add_node("response_node", response_node)
    graph.add_node("log_node", log_node)
    graph.add_node("escalation_handler", escalation_handler_node(compiled_escalation))
    graph.add_node("notification_node", notification_node)

    # Routing: classifier uses Command(goto=...) for conditional branching
    # All branches (response, log, escalation) route to notification via Command
    graph.add_edge(START, "classifier_node")
    # The classifier node performs dynamic routing using Command(goto=...).
    # The graph does not define static outgoing edges from the classifier node.
    # Each branch ultimately targets the notification node after action.
    graph.set_finish_point("notification_node")

    return graph.compile(checkpointer=MemorySaver())
