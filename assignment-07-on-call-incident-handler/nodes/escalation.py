from langgraph.types import Command

from state import IncidentState


def root_cause_node(state: IncidentState, runtime: object) -> Command:
    incident = state["incident"]
    service = incident["service"]
    error = incident["error"]
    affected = incident["affected_users"]
    region = incident["region"]
    # Generate dynamic hypothesis based on incident data
    if "connection" in error.lower() or "pool" in error.lower():
        hypothesis = f"The {service} database connection pool has been exhausted under high demand."
    elif "rotation" in error.lower() or "jwt" in error.lower():
        hypothesis = f"A failed key rotation process has blocked authentication in {service}."
    else:
        hypothesis = f"The {service} service has encountered a critical degradation in {region}."
    evidence = [
        f"Affected users count is {affected}, signaling a broad outage.",
        f"Error type is {error}, which points to a {service}-layer issue.",
        f"Region is {region}, so the incident scope is localized to {region}.",
    ]
    message = (
        f"Most likely cause: {hypothesis} "
        "Evidence:\n"
        f"- {evidence[0]}\n"
        f"- {evidence[1]}\n"
        f"- {evidence[2]}"
    )
    return Command(update={"root_cause": message}, goto="remediation_node")


def remediation_node(state: IncidentState, runtime: object) -> Command:
    incident = state["incident"]
    service = incident["service"]
    region = incident["region"]
    steps = "\n".join([
        f"Step 1 (5 min): Check {service} DB pool limits in {region} — run: psql -c \"SELECT count(*) FROM pg_stat_activity;\" on the primary node.",
        f"Step 2 (10 min): Restart the {service} worker pool and clear stale connections in {region}.",
        f"Step 3 (15 min): Increase the DB connection pool threshold for {service} if the current limit is saturated.",
        f"Step 4 (20 min): Validate service config and deploy the corrected connection pool settings to {service} in {region}.",
        f"Step 5 (30 min): Monitor the pool utilization for 15 minutes and confirm recovery before closing the ticket.",
    ])
    return Command(update={"remediation_steps": steps}, goto="pagerduty_node")


def pagerduty_node(state: IncidentState, runtime: object) -> dict[str, str]:
    incident = state["incident"]
    pagerduty_counter = state.get("pagerduty_counter", 0)
    roster = ["Alex", "Priya", "Jordan"]
    assignee = roster[pagerduty_counter % len(roster)]
    # preserve the cycle count for the main graph state
    message = (
        f"  PAGERDUTY ALERT | Incident: {incident['incident_id']} | Severity: {incident['severity'].upper()} | "
        f"Service: {incident['service']} | Assigned to: {assignee} | "
        f"Runbook: https://runbooks.internal/{incident['service']}/p0"
    )
    return {"pagerduty_alert": message, "pagerduty_counter": pagerduty_counter + 1}
