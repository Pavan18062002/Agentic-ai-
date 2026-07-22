from langgraph.types import Command

from state import IncidentState


def _incident_summary(incident: dict[str, object]) -> str:
    return f"{incident['incident_id']}: {incident['service']} — {incident['error']} ({incident['affected_users']} users affected)"


def classifier_node(state: IncidentState, runtime: object) -> Command:
    incident = state["incident"]
    incident_history = state.get("incident_history", [])
    summary = _incident_summary(incident)
    service = incident["service"]
    same_service_entries = [entry for entry in incident_history if service in entry]
    cross_reference_note = None
    if same_service_entries:
        first = same_service_entries[0]
        cross_reference_note = (
            f"Note: This is the second {service} incident this shift. {first.split(':')[0]} "
            f"involved {first.split('—')[1].strip()} — check if root cause is related."
        )
    incident_history = incident_history + [summary]
    severity = incident["severity"].lower()
    current_path = "escalation" if severity == "critical" else "response" if severity == "high" else "monitor"
    update = {
        "incident_history": incident_history,
        "cross_reference_note": cross_reference_note,
        "current_path": current_path,
    }
    if severity == "critical":
        # Critical incidents require escalation review and PagerDuty assignment.
        return Command(update=update, goto="escalation_handler")
    if severity == "high":
        # High-severity incidents take the response path.
        return Command(update=update, goto="response_node")
    # Low-severity incidents should be logged and monitored.
    return Command(update=update, goto="log_node")
