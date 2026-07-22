import json
from pathlib import Path
from typing import Any, Callable, Dict, Optional

Config = Dict[str, Any]
State = Dict[str, Any]
Incident = Dict[str, Any]


class MemorySaver:
    def __init__(self, storage_dir: str = "memory") -> None:
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, thread_id: str) -> Path:
        return self.storage_dir / f"{thread_id}.json"

    def load(self, thread_id: str) -> State:
        path = self._path(thread_id)
        if path.exists():
            with path.open("r", encoding="utf-8") as handle:
                state = json.load(handle)
            return state
        return {"incident_history": [], "pagerduty_counter": 0}

    def save(self, thread_id: str, state: State) -> None:
        path = self._path(thread_id)
        with path.open("w", encoding="utf-8") as handle:
            json.dump(state, handle, indent=2)


class StateGraph:
    def __init__(self, name: str, nodes: Dict[str, Callable], start_node: str) -> None:
        self.name = name
        self.nodes = nodes
        self.start_node = start_node

    def compile(self, checkpointer: Optional[MemorySaver] = None) -> "CompiledGraph":
        return CompiledGraph(self, checkpointer)


class CompiledGraph:
    def __init__(self, graph: StateGraph, checkpointer: Optional[MemorySaver]) -> None:
        self.graph = graph
        self.checkpointer = checkpointer

    def run(self, incident: Incident, config: Config) -> Dict[str, Any]:
        thread_id = self._thread_id(config)
        state = self.checkpointer.load(thread_id) if self.checkpointer else {"incident_history": [], "pagerduty_counter": 0}
        payload: Dict[str, Any] = {"incident": incident, "state": state, "config": config, "messages": []}
        current = self.graph.start_node
        while current:
            node = self.graph.nodes[current]
            result = node(payload)
            current = result.get("next")
            payload["messages"].append(result.get("message", ""))
        if self.checkpointer:
            self.checkpointer.save(thread_id, state)
        return payload

    @staticmethod
    def _thread_id(config: Config) -> str:
        return config.get("configurable", {}).get("thread_id", "default-thread")


def _incident_summary(incident: Incident) -> str:
    return f"{incident['incident_id']}: {incident['service']} — {incident['error']} ({incident['affected_users']} users affected)"


def build_escalation_graph() -> StateGraph:
    roster = ["Alex", "Priya", "Jordan"]

    def root_cause_node(payload: Dict[str, Any]) -> Dict[str, Any]:
        incident = payload["incident"]
        evidence = [
            f"Affected users count is {incident['affected_users']}, signaling a broad outage.",
            f"Error type is {incident['error']}, which points to a connection-layer saturation issue.",
            f"Region is {incident['region']}, so the incident scope is localized to {incident['region']}.",
        ]
        message = (
            "Most likely cause: The payment gateway DB connection pool has been exhausted under heavy traffic. "
            "Evidence:\n"
            f"- {evidence[0]}\n"
            f"- {evidence[1]}\n"
            f"- {evidence[2]}"
        )
        payload["root_cause"] = message
        return {"next": "remediation_node", "message": message}

    def remediation_node(payload: Dict[str, Any]) -> Dict[str, Any]:
        incident = payload["incident"]
        service = incident["service"]
        region = incident["region"]
        steps = [
            f"Step 1 (5 min): Check {service} DB pool limits in {region} — run: psql -c \"SELECT count(*) FROM pg_stat_activity;\" on the primary node.",
            f"Step 2 (10 min): Restart the {service} worker pool and clear stale connections in {region}.",
            f"Step 3 (15 min): Increase the DB connection pool threshold for {service} if the current limit is saturated.",
            f"Step 4 (20 min): Validate service config and deploy the corrected connection pool settings to {service} in {region}.",
            f"Step 5 (30 min): Monitor the pool utilization for 15 minutes and confirm recovery before closing the ticket.",
        ]
        message = "\n".join(steps)
        payload["remediation_steps"] = steps
        return {"next": "pagerduty_node", "message": message}

    def pagerduty_node(payload: Dict[str, Any]) -> Dict[str, Any]:
        incident = payload["incident"]
        state = payload["state"]
        counter = state.get("pagerduty_counter", 0)
        assignee = roster[counter % len(roster)]
        state["pagerduty_counter"] = counter + 1
        message = (
            f"  PAGERDUTY ALERT | Incident: {incident['incident_id']} | Severity: {incident['severity'].upper()} | "
            f"Service: {incident['service']} | Assigned to: {assignee} | "
            f"Runbook: https://runbooks.internal/{incident['service']}/p0"
        )
        payload["pagerduty_alert"] = message
        return {"next": None, "message": message}

    return StateGraph(
        name="escalation_subgraph",
        nodes={
            "root_cause_node": root_cause_node,
            "remediation_node": remediation_node,
            "pagerduty_node": pagerduty_node,
        },
        start_node="root_cause_node",
    )


def build_main_graph(escalation_app: CompiledGraph) -> CompiledGraph:
    def classifier_node(payload: Dict[str, Any]) -> Dict[str, Any]:
        incident = payload["incident"]
        state = payload["state"]
        history = state.setdefault("incident_history", [])
        summary = _incident_summary(incident)
        same_service = None
        service = incident["service"]
        previous = [entry for entry in history if service in entry]
        if previous:
            first = previous[0]
            same_service = (
                f"Note: This is the second {service} incident this shift. {first.split(':')[0]} "
                f"involved {first.split('—')[1].strip()} — check if root cause is related."
            )
        history.append(summary)
        payload["cross_reference_note"] = same_service
        severity = incident["severity"].lower()
        if severity == "critical":
            payload["current_path"] = "escalation"
            return {"next": "escalation_handler", "message": summary}
        if severity == "high":
            return {"next": "response_node", "message": summary}
        return {"next": "log_node", "message": summary}

    def response_node(payload: Dict[str, Any]) -> Dict[str, Any]:
        incident = payload["incident"]
        note = payload.get("cross_reference_note")
        steps = (
            f"Step 1 (15 min): Roll back the key rotation job and restart the {incident['service']} service. "
            f"Step 2 (30 min): Re-run key rotation using the verified config from last successful deployment. "
            f"Step 3 (45 min): Validate JWT sign and verify across all active sessions."
        )
        if note:
            steps = f"{steps} {note}"
        steps = f"{steps} Estimated time to resolution: 1 hour."
        payload["response_plan"] = steps
        return {"next": "notification_node", "message": steps}

    def log_node(payload: Dict[str, Any]) -> Dict[str, Any]:
        incident = payload["incident"]
        note = payload.get("cross_reference_note")
        message = (
            f"{incident['incident_id']} logged for monitoring. No immediate action required. "
            f"Added to watch list: {incident['service']} {incident['error']}."
        )
        if note:
            message = f"{message} {note}"
        payload["log_message"] = message
        return {"next": "notification_node", "message": message}

    def escalation_handler(payload: Dict[str, Any]) -> Dict[str, Any]:
        incident = payload["incident"]
        escalation_result = escalation_app.run(incident, payload["config"])
        payload["escalation_result"] = escalation_result
        return {"next": "notification_node", "message": escalation_result["messages"][-1]}

    def notification_node(payload: Dict[str, Any]) -> Dict[str, Any]:
        incident = payload["incident"]
        if payload.get("current_path") == "escalation":
            summary = (
                f"Critical incident escalated into the sub-graph and pager duty has been notified. "
                f"The on-call team is now handling {incident['incident_id']} for {incident['service']} in priority mode."
            )
        elif payload.get("response_plan"):
            summary = (
                f"High-severity incident has a direct response plan with three immediate steps. "
                f"The plan for {incident['incident_id']} is ready for execution and estimated resolution is under one hour."
            )
        else:
            summary = (
                f"The incident was acknowledged and added to monitoring. "
                f"The team will track {incident['incident_id']} and watch for an escalation pattern."
            )
        payload["notification_summary"] = summary
        print(summary)
        if payload.get("current_path") == "escalation":
            escalation = payload["escalation_result"]
            print(escalation["messages"][0])
            print(escalation["messages"][1])
            print(escalation["messages"][2])
        return {"next": None, "message": summary}

    graph = StateGraph(
        name="main_graph",
        nodes={
            "classifier_node": classifier_node,
            "response_node": response_node,
            "log_node": log_node,
            "escalation_handler": escalation_handler,
            "notification_node": notification_node,
        },
        start_node="classifier_node",
    )
    return graph.compile(checkpointer=MemorySaver())


def load_incident_json(path: str) -> Incident:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def build_main_app() -> CompiledGraph:
    escalation_graph = build_escalation_graph()
    compiled_escalation = escalation_graph.compile(checkpointer=None)
    return build_main_graph(compiled_escalation)
