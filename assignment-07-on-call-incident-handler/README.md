# Assignment 07 — On-Call Incident Handler

This repository implements a two-level incident handling system with nested graph logic, `MemorySaver` thread-scoped persistence, and an escalation sub-graph for critical incidents. The system uses LangGraph's `StateGraph` and command-based routing to dynamically dispatch incidents to appropriate handlers.

## Files

- `main.py` — refactored entrypoint that invokes `build_main_app()`.
- `state.py` — TypedDict definitions for `Incident` and `IncidentState`.
- `graphs/main_graph.py` — main graph builder with 5 nodes and command-based routing.
- `graphs/escalation_graph.py` — separate escalation sub-graph (3 nodes, compiled independently).
- `nodes/classifier.py` — routes incidents by severity and appends summaries to incident_history.
- `nodes/response.py` — handles HIGH severity with 3-step response plan.
- `nodes/log.py` — handles LOW severity and acknowledges in watch list.
- `nodes/notification.py` — final node that summarizes actions taken.
- `nodes/escalation.py` — root_cause_node, remediation_node, pagerduty_node for critical escalation.
- `utils/incident_loader.py` — JSON incident loader utility.
- `incident_01.json`, `incident_02.json`, `incident_03.json` — sample incident payloads (repo root).
- `requirements.txt` — dependencies (langgraph, openai, python-dotenv).
- `.env.example` — configuration template.

## Design Summary

- **Graph Architecture:** Main graph with command-based dynamic routing (no static edges from classifier) + separate escalation sub-graph.
- **Memory Persistence:** `MemorySaver` persists `incident_history` and `pagerduty_counter` to `memory/shift-2024-11-15.json`.
- **Escalation Isolation:** Escalation sub-graph is compiled separately and invoked only for CRITICAL incidents.
- **Thread-Scoped State:** All three incidents use `thread_id = 'shift-2024-11-15'` to share incident_history and pagerduty roster state.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│ MAIN GRAPH (StateGraph with MemorySaver persistence)                           │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│  START                                                                          │
│    │                                                                            │
│    ├──→ classifier_node (reads incident, extracts fields, routes by severity) │
│    │                                                                            │
│    │  [Command(goto="escalation_handler") | "response_node" | "log_node"]   │
│    │                                                                            │
│    ├──────────────────┬──────────────────┬──────────────────┐                 │
│    │                  │                  │                  │                 │
│    ↓ CRITICAL         ↓ HIGH             ↓ LOW              │                 │
│ escalation_handler  response_node      log_node            │                 │
│    │                  │                  │                  │                 │
│    │ (invokes         │ (3-step          │ (monitoring      │                 │
│    │  sub-graph)      │  response plan)  │  acknowledgment) │                 │
│    │                  │                  │                  │                 │
│    └──────────────────┴──────────────────┴──────────────────┘                 │
│                        │                                                       │
│                        ↓                                                       │
│                  notification_node (path-aware 2-sentence summary)           │
│                        │                                                       │
│                        ↓                                                       │
│                       END                                                      │
│                                                                                 │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ ESCALATION SUB-GRAPH (compiled independently, no persistence)                  │
│ Invoked only from escalation_handler for CRITICAL incidents                    │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│  root_cause_node (dynamic hypothesis based on error type)                      │
│         │                                                                       │
│         ↓                                                                       │
│  remediation_node (5 concrete steps with time estimates: 5/10/15/20/30 min)   │
│         │                                                                       │
│         ↓                                                                       │
│  pagerduty_node (round-robin roster: Alex→Priya→Jordan)                       │
│         │                                                                       │
│         ↓                                                                       │
│  [Returns to parent state in main graph]                                       │
│                                                                                 │
└─────────────────────────────────────────────────────────────────────────────────┘

MEMORY MODEL (Thread-scoped via thread_id="shift-2024-11-15"):
  ├─ incident_history: List of all incidents processed (accumulated)
  ├─ pagerduty_counter: Round-robin counter for on-call roster assignment
  └─ [Persisted to memory/shift-2024-11-15.json after each invoke]
```

## Graph Nodes

**Main graph:**
- `classifier_node` — Reads incident JSON, extracts fields (incident_id, severity, service, error, affected_users, region). Appends one-line summary to incident_history. Routes via Command based on severity (critical → escalation_handler, high → response_node, low → log_node).
- `response_node` — HIGH severity only. Generates exactly 3 immediate action steps with 15/30/45 min estimates. Includes cross-reference note if same service in history. Ends with "Estimated time to resolution: 1 hour."
- `log_node` — LOW severity only. Acknowledges incident and adds to watch list. Includes cross-reference note if same service in history.
- `notification_node` — All severity paths converge here. Prints 2-sentence summary differentiating escalation vs. response vs. monitoring paths.

**Escalation sub-graph (CRITICAL only):**
- `root_cause_node` — Generates dynamic hypothesis based on incident error type. References affected_users, error, and region in evidence bullets.
- `remediation_node` — Produces exactly 5 remediation steps with bracketed time estimates (5/10/15/20/30 min). Each step is concrete (references service and region).
- `pagerduty_node` — Outputs: `PAGERDUTY ALERT | Incident: INC-XXX | Severity: CRITICAL | Service: <service> | Assigned to: <roster[counter % 3]> | Runbook: https://runbooks.internal/<service>/p0`. Roster: Alex, Priya, Jordan (round-robin).

## Memory Behavior

- **Thread ID:** `shift-2024-11-15` (same across all 3 incident calls).
- **Persistence:** `MemorySaver` saves after each invoke to `memory/shift-2024-11-15.json`.
- **incident_history:** Accumulated one-line summaries of all incidents.
- **pagerduty_counter:** Incremented each time escalation_handler completes; enables round-robin roster assignment.
- **Cross-Reference Logic:** When INC-003 arrives, classifier detects "payment-gateway" in incident_history (from INC-001), appends cross-reference note to response/log node output.

## Environment Setup

Create a local `.env` from `.env.example`:

```powershell
copy .env.example .env
# Add OpenAI API key if needed (optional for this assignment)
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Run the incident handler:

```powershell
python main.py
```

Or use the original single-file implementation:

```powershell
python run_incidents.py
```

## Memory Persistence Trace

After processing all 3 incidents with `thread_id = 'shift-2024-11-15'`:

### After INC-001 (CRITICAL):
```
incident_history = [
  "INC-001: payment-gateway — DB connection pool exhausted (2340 users affected)"
]
pagerduty_counter = 1
```

### After INC-002 (HIGH):
```
incident_history = [
  "INC-001: payment-gateway — DB connection pool exhausted (2340 users affected)",
  "INC-002: user-auth — JWT key rotation failed (450 users affected)"
]
pagerduty_counter = 1  # unchanged (no escalation)
```

### After INC-003 (LOW):
```
incident_history = [
  "INC-001: payment-gateway — DB connection pool exhausted (2340 users affected)",
  "INC-002: user-auth — JWT key rotation failed (450 users affected)",
  "INC-003: payment-gateway — Elevated 503 rate post-recovery (210 users affected)"
]
pagerduty_counter = 1  # unchanged
```

## Sample Execution Transcript

```
============================================================
Processing incident_01.json
Action node output:
Most likely cause: The payment-gateway database connection pool has been exhausted under high demand. Evidence:
- Affected users count is 2340, signaling a broad outage.
- Error type is DB connection pool exhausted, which points to a payment-gateway-layer issue.
- Region is ap-south-1, so the incident scope is localized to ap-south-1.
Step 1 (5 min): Check payment-gateway DB pool limits in ap-south-1 — run: psql -c "SELECT count(*) FROM pg_stat_activity;" on the primary node.
Step 2 (10 min): Restart the payment-gateway worker pool and clear stale connections in ap-south-1.
Step 3 (15 min): Increase the DB connection pool threshold for payment-gateway if the current limit is saturated.
Step 4 (20 min): Validate service config and deploy the corrected connection pool settings to payment-gateway in ap-south-1.
Step 5 (30 min): Monitor the pool utilization for 15 minutes and confirm recovery before closing the ticket.
  PAGERDUTY ALERT | Incident: INC-001 | Severity: CRITICAL | Service: payment-gateway | Assigned to: Alex | Runbook: https://runbooks.internal/payment-gateway/p0
Output summary:
Critical incident escalated into the sub-graph and pager duty has been notified. The on-call team is now handling INC-001 for payment-gateway in priority mode.
Incident history:
- INC-001: payment-gateway — DB connection pool exhausted (2340 users affected)

============================================================
Processing incident_02.json
Action node output:
Step 1 (15 min): Roll back the key rotation job and restart the user-auth service. Step 2 (30 min): Re-run key rotation using the verified config from last successful deployment. Step 3 (45 min): Validate JWT sign and verify across all active sessions. Estimated time to resolution: 1 hour.
Output summary:
High-severity incident has a direct response plan with three immediate steps. The plan for INC-002 is ready for execution and estimated resolution is under one hour.
Incident history:
- INC-001: payment-gateway — DB connection pool exhausted (2340 users affected)
- INC-002: user-auth — JWT key rotation failed (450 users affected)

============================================================
Processing incident_03.json
Action node output:
INC-003 logged for monitoring. No immediate action required. Added to watch list: payment-gateway Elevated 503 rate post-recovery. Note: This is the second payment-gateway incident this shift. INC-001 involved DB connection pool exhausted (2340 users affected) — check if root cause is related.
Output summary:
The incident was acknowledged and added to monitoring. The team will track INC-003 and watch for an escalation pattern.
Incident history:
- INC-001: payment-gateway — DB connection pool exhausted (2340 users affected)
- INC-002: user-auth — JWT key rotation failed (450 users affected)
- INC-003: payment-gateway — Elevated 503 rate post-recovery (210 users affected)
```

## Implementation Notes

- **Command-based Routing:** The classifier_node uses `Command(goto=...)` to dynamically route; no static edges from classifier ensure correct flow.
- **Separate Sub-graph Compilation:** `escalation_graph.py` compiles independently with `checkpointer=False`; main graph compiles with `checkpointer=MemorySaver()`.
- **Dynamic Root Cause:** `root_cause_node` analyzes error type and generates contextual hypotheses (connection pool vs. key rotation vs. generic degradation).
- **Cross-Reference Detection:** Classifier checks if `service in incident_history`; appends note only on match.
- **PagerDuty Roster:** Counter persists in state across calls; determines assignee via `roster[counter % 3]`.


## Notes

- The solution uses Python 3.12 and includes `openai`, `python-dotenv`, and `langgraph` dependencies.
- All sample incident JSON files are present in the repo root.
- Escalation logic is compiled separately as requested.

## Verified Console Output

The script was executed successfully with exit code `0`.

### run_incidents.py output

- `Processing incident_01.json`
- `Critical incident escalated into the sub-graph and pager duty has been notified. The on-call team is now handling INC-001 for payment-gateway in priority mode.`
- `Most likely cause: The payment gateway DB connection pool has been exhausted under heavy traffic.`
- `- Affected users count is 2340, signaling a broad outage.`
- `- Error type is DB connection pool exhausted, which points to a connection-layer saturation issue.`
- `- Region is ap-south-1, so the incident scope is localized to ap-south-1.`
- `Step 1 (5 min): Check payment-gateway DB pool limits in ap-south-1 — run: psql -c "SELECT count(*) FROM pg_stat_activity;" on the primary node.`
- `Step 2 (10 min): Restart the payment-gateway worker pool and clear stale connections in ap-south-1.`
- `Step 3 (15 min): Increase the DB connection pool threshold for payment-gateway if the current limit is saturated.`
- `Step 4 (20 min): Validate service config and deploy the corrected connection pool settings to payment-gateway in ap-south-1.`
- `Step 5 (30 min): Monitor the pool utilization for 15 minutes and confirm recovery before closing the ticket.`
- `PAGERDUTY ALERT | Incident: INC-001 | Severity: CRITICAL | Service: payment-gateway | Assigned to: Alex | Runbook: https://runbooks.internal/payment-gateway/p0`
- `Processing incident_02.json`
- `High-severity incident has a direct response plan with three immediate steps. The plan for INC-002 is ready for execution and estimated resolution is under one hour.`
- `Processing incident_03.json`
- `The incident was acknowledged and added to monitoring. The team will track INC-003 and watch for an escalation pattern.`
- `INC-003 logged for monitoring. No immediate action required. Added to watch list: payment-gateway Elevated 503 rate post-recovery. Note: This is the second payment-gateway incident this shift. INC-001 involved DB connection pool exhausted (2340 users affected) — check if root cause is related.`
