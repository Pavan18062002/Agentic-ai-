from langgraph.types import Command

from state import IncidentState


def log_node(state: IncidentState, runtime: object) -> Command:
    incident = state["incident"]
    note = state.get("cross_reference_note") or ""
    message = (
        f"{incident['incident_id']} logged for monitoring. No immediate action required. "
        f"Added to watch list: {incident['service']} {incident['error']}."
    )
    if note:
        message = f"{message} {note}"
    return Command(update={"log_message": message}, goto="notification_node")
