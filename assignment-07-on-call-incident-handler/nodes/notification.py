from state import IncidentState


def notification_node(state: IncidentState, runtime: object) -> dict[str, str]:
    incident = state["incident"]
    current_path = state.get("current_path", "")
    if current_path == "escalation":
        summary = (
            f"Critical incident escalated into the sub-graph and pager duty has been notified. "
            f"The on-call team is now handling {incident['incident_id']} for {incident['service']} in priority mode."
        )
    elif current_path == "response":
        summary = (
            f"High-severity incident has a direct response plan with three immediate steps. "
            f"The plan for {incident['incident_id']} is ready for execution and estimated resolution is under one hour."
        )
    elif current_path == "monitor":
        summary = (
            f"The incident was acknowledged and added to monitoring. "
            f"The team will track {incident['incident_id']} and watch for an escalation pattern."
        )
    else:
        summary = (
            f"The incident {incident['incident_id']} has been processed. "
            f"Status: {current_path if current_path else 'logged'}"
        )
    return {"notification_summary": summary}
