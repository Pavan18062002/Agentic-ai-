from typing import TypedDict


class Incident(TypedDict):
    incident_id: str
    severity: str
    service: str
    error: str
    affected_users: int
    region: str


class IncidentState(TypedDict, total=False):
    incident: Incident
    incident_history: list[str]
    pagerduty_counter: int
    cross_reference_note: str
    current_path: str
    response_plan: str
    log_message: str
    notification_summary: str
    root_cause: str
    remediation_steps: str
    pagerduty_alert: str
