from langgraph.types import Command

from state import IncidentState


def response_node(state: IncidentState, runtime: object) -> Command:
    incident = state["incident"]
    note = state.get("cross_reference_note") or ""
    steps = (
        f"Step 1 (15 min): Roll back the key rotation job and restart the {incident['service']} service. "
        f"Step 2 (30 min): Re-run key rotation using the verified config from last successful deployment. "
        f"Step 3 (45 min): Validate JWT sign and verify across all active sessions."
    )
    if note:
        steps = f"{steps} {note}"
    steps = f"{steps} Estimated time to resolution: 1 hour."
    return Command(update={"response_plan": steps}, goto="notification_node")
