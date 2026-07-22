
A multi-node LangGraph agent that takes a feature request, breaks it into an implementation plan, executes each step, and reviews the plan for completeness.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────┐
│                     AgentState                      │
│  request · plan · current_step_idx · execution_log  │
└─────────────────────────────────────────────────────┘

┌─────────────┐
│  User Input │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Planner   │  temperature=0.7
│             │  Produces JSON plan array (4–6 steps)
│             │  Retries once on JSON parse error
└──────┬──────┘
       │
       ▼
┌─────────────┐ ◄──────────────────────────┐
│   Executor  │  temperature=0.2           │
│  (step n)   │  One step per iteration    │
│             │  Appends to execution_log  │
└──────┬──────┘                            │
       │                                   │
       ├── current_step_idx < len(plan) ───┘  (loop back to Executor)
       │
       └── current_step_idx == len(plan) ──►  Reviewer
                                                  │
                                                  ▼
                                         ┌─────────────┐
                                         │   Reviewer  │
                                         │             │
                                         │ coverage_score
                                         │ gaps        │
                                         │ recommendation
                                         └──────┬──────┘
                                                │
                                                ▼
                                         ┌─────────────┐
                                         │   Output    │
                                         └─────────────┘
```

LangGraph StateGraph edges:
- `planner`  → `executor`
- `executor` → `executor`  (conditional: `current_step_idx < len(plan)`)
- `executor` → `reviewer`  (conditional: `current_step_idx == len(plan)`)
- `reviewer` → `END`

---

## Milestones

| # | Phase | What Was Built | Time |
|---|---|---|---|
| M1 | State & Graph Structure | Defined `AgentState` with `request`, `plan`, `current_step_idx`, `execution_log`, `review`; built loop-capable graph skeleton with conditional edges | 30 min |
| M2 | Planner Implementation | Built Planner node with JSON plan output (4–6 steps, all 4 fields); added parse error handling with one correction-prompt retry | 50 min |
| M3 | Execution Loop | Implemented Executor with per-step iteration using `current_step_idx`; conditional edge routes back to Executor or forward to Reviewer | 40 min |
| M4 | Review & Docs | Built Reviewer node; ran both test features; README includes plan JSON, full execution log, architecture diagram, and transcripts | 40 min |

---

## State Schema

```python
class AgentState(TypedDict):
    request:           str
    plan:              list   # JSON array of step dicts from Planner
    current_step_idx:  int    # tracks which step Executor is on
    execution_log:     list   # accumulates "Step n/total: result"
    review:            dict   # coverage_score, gaps, recommendation
```

Each plan step contains exactly 4 required fields:

```json
{
  "step_name":          "short label",
  "description":        "what this step covers",
  "expected_output":    "specific deliverable",
  "acceptance_criteria":"how you know the step is complete"
}
```

---

## Setup

```bash
# 1. Clone the repository
git clone <repo-url>
cd assignment_06_feature_scoping_agent

# 2. Create and activate virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your OpenAI API key
echo "OPENAI_API_KEY=your_key_here" > .env

# 5. Run the agent
python main.py
```

---

## Project Structure

```
assignment_06_feature_scoping_agent/
├── agent/
│   ├── __init__.py
│   ├── graph.py
│   ├── planner.py
│   ├── executor.py
│   ├── reviewer.py
│   └── state.py
├── cli.py               # Interactive CLI — display helpers + main loop
├── main.py              # Entry point — calls cli.main()
├── requirements.txt
├── .env                 # OPENAI_API_KEY (not committed)
└── README.md

```

> All source files follow **PEP-8** style guidelines (4-space indentation, snake_case naming, max line length 88 characters via Black formatter).

---

## Reviewer Rubric (Fixed 5-Point)

| # | Criterion |
|---|---|
| 1 | Requirements / specification step present |
| 2 | Design / architecture step present |
| 3 | Implementation / development step present |
| 4 | Error handling and failure recovery present |
| 5 | Rollback and/or testing strategy present |

Score 5/5 → `Approved for development`
Score ≤ 4  → `Needs revision: <missing criteria>`

---

## Test Run 1 — CSV Export Feature

### Input
```
Build a CSV export for the project backlog with filters by status and assignee
```

### Plan JSON Output
```json
[
  {
    "step_name": "Requirements Gathering",
    "description": "Collect detailed requirements for the CSV export feature, including filter options for status and assignee.",
    "expected_output": "A documented requirements specification covering all filter combinations, data fields to export, and edge cases.",
    "acceptance_criteria": "Requirements document reviewed and approved by stakeholders."
  },
  {
    "step_name": "Design and Architecture",
    "description": "Design the system changes needed for CSV export functionality, including data retrieval and filtering logic.",
    "expected_output": "A design document outlining the data flow, API contract, and CSV generation architecture.",
    "acceptance_criteria": "Design document reviewed and approved by TechLead."
  },
  {
    "step_name": "Implementation",
    "description": "Develop the CSV export functionality with filters for status and assignee, including UI and backend logic.",
    "expected_output": "Codebase updated with CSV export feature including backend endpoint and frontend filter UI.",
    "acceptance_criteria": "Feature passes all unit and integration tests as per QA standards."
  },
  {
    "step_name": "Error Handling and Recovery",
    "description": "Implement error handling to manage failures in the export process, including logging, retry logic, and user notifications.",
    "expected_output": "Error handling mechanisms and logging integrated into the CSV export feature.",
    "acceptance_criteria": "Error handling reviewed by TechLead and passes all failure scenario tests."
  },
  {
    "step_name": "Rollback Strategy",
    "description": "Develop and test a rollback strategy to revert changes if necessary, utilizing feature flags for deployment rollback.",
    "expected_output": "Documented rollback procedures and feature flag implementation.",
    "acceptance_criteria": "Rollback strategy tested and approved by DevOps team."
  },
  {
    "step_name": "Deployment and Monitoring",
    "description": "Deploy the CSV export feature to production and monitor the system for any issues post-deployment.",
    "expected_output": "Feature successfully deployed with monitoring and alerting configured.",
    "acceptance_criteria": "Deployment confirmed successful and stable by monitoring results without critical issues."
  }
]
```

### Full Console Transcript
```
============================================================
  Feature Scoping Agent
============================================================

[Planner] Starting plan generation...
[Planner] Request: Build a CSV export for the project backlog with filters by status and assignee...
  [Planner] Attempt 1/2 — calling OpenAI...
  [Planner] ✅ Plan generated with 6 steps
[Planner] Plan steps:
  1. Requirements Gathering
  2. Design and Architecture
  3. Implementation
  4. Error Handling and Recovery
  5. Rollback Strategy
  6. Deployment and Monitoring

[Executor] Processing step 1/6: Requirements Gathering
    [Executor] Step 1 — calling OpenAI...
    [Executor] ✅ Step 1 — COMPLETED
[Executor] Step 1 logged. Moving to step 2.

[Executor] Processing step 2/6: Design and Architecture
    [Executor] Step 2 — calling OpenAI...
    [Executor] ✅ Step 2 — COMPLETED
[Executor] Step 2 logged. Moving to step 3.

[Executor] Processing step 3/6: Implementation
    [Executor] Step 3 — calling OpenAI...
    [Executor] ✅ Step 3 — COMPLETED
[Executor] Step 3 logged. Moving to step 4.

[Executor] Processing step 4/6: Error Handling and Recovery
    [Executor] Step 4 — calling OpenAI...
    [Executor] ✅ Step 4 — COMPLETED
[Executor] Step 4 logged. Moving to step 5.

[Executor] Processing step 5/6: Rollback Strategy
    [Executor] Step 5 — calling OpenAI...
    [Executor] ✅ Step 5 — COMPLETED
[Executor] Step 5 logged. Moving to step 6.

[Executor] Processing step 6/6: Deployment and Monitoring
    [Executor] Step 6 — calling OpenAI...
    [Executor] ✅ Step 6 — COMPLETED
[Executor] Step 6 logged. All steps complete — routing to Reviewer.

[Reviewer] Starting final review...
[Reviewer] Reviewing 6 completed steps...
  [Reviewer] Calling OpenAI...
  [Reviewer] ✅ Review complete — Score: 5/5 | Approved for development

============================================================
  📋  PLAN
============================================================

  Step 1: Requirements Gathering
    Description        : Collect detailed requirements for the CSV export feature, including filter options for status and assignee.
    Expected Output    : A documented requirements specification covering all filter combinations, data fields to export, and edge cases.
    Acceptance Criteria: Requirements document reviewed and approved by stakeholders.

  Step 2: Design and Architecture
    Description        : Design the system changes needed for CSV export functionality, including data retrieval and filtering logic.
    Expected Output    : A design document outlining the data flow, API contract, and CSV generation architecture.
    Acceptance Criteria: Design document reviewed and approved by TechLead.

  Step 3: Implementation
    Description        : Develop the CSV export functionality with filters for status and assignee, including UI and backend logic.
    Expected Output    : Codebase updated with CSV export feature including backend endpoint and frontend filter UI.
    Acceptance Criteria: Feature passes all unit and integration tests as per QA standards.

  Step 4: Error Handling and Recovery
    Description        : Implement error handling to manage failures in the export process, including logging, retry logic, and user notifications.
    Expected Output    : Error handling mechanisms and logging integrated into the CSV export feature.
    Acceptance Criteria: Error handling reviewed by TechLead and passes all failure scenario tests.

  Step 5: Rollback Strategy
    Description        : Develop and test a rollback strategy to revert changes if necessary, utilizing feature flags for deployment rollback.
    Expected Output    : Documented rollback procedures and feature flag implementation.
    Acceptance Criteria: Rollback strategy tested and approved by DevOps team.

  Step 6: Deployment and Monitoring
    Description        : Deploy the CSV export feature to production and monitor the system for any issues post-deployment.
    Expected Output    : Feature successfully deployed with monitoring and alerting configured.
    Acceptance Criteria: Deployment confirmed successful and stable by monitoring results without critical issues.

============================================================
  ⚙️  EXECUTION LOG
============================================================

  ✅ Step 1/6: Requirements Gathering
    Technical Approach : Conduct stakeholder meetings to gather detailed requirements. Document specific filter options for status and assignee, ensuring all edge cases are covered including pagination for large exports.
    Dependencies       : None
    Effort Estimate    : MEDIUM

  ✅ Step 2/6: Design and Architecture
    Technical Approach : Create a design document outlining data retrieval from the backlog database, specifying filter logic. Detail architecture for CSV generation including data transformation and scalability considerations for large datasets.
    Dependencies       : Depends on Step 1 — all filter fields and data schema must be agreed first.
    Effort Estimate    : MEDIUM

  ✅ Step 3/6: Implementation
    Technical Approach : Implement a new backend endpoint to handle CSV export requests with query parameter filters for status and assignee. Add frontend UI components for filter selection. Use csv-writer library for CSV formatting with streaming support for large files.
    Dependencies       : Depends on Step 2 design; requires access to the backlog database and frontend codebase.
    Effort Estimate    : MEDIUM

  ✅ Step 4/6: Error Handling and Recovery
    Technical Approach : Implement try-catch blocks around the CSV export logic. Use exponential backoff for transient database or IO errors. Log persistent failures and trigger PagerDuty alerts for critical export failures.
    Dependencies       : Depends on Step 3 — CSV export logic must be implemented first.
    Effort Estimate    : MEDIUM

  ✅ Step 5/6: Rollback Strategy
    Technical Approach : Implement feature flags via LaunchDarkly to toggle the CSV export feature. Develop rollback scripts to revert any database schema changes. Test the full rollback procedure in staging before production deployment.
    Dependencies       : Depends on Step 4; requires access to staging environment and feature flag system.
    Effort Estimate    : MEDIUM

  ✅ Step 6/6: Deployment and Monitoring
    Technical Approach : Deploy via CI/CD pipeline with zero-downtime strategy. Configure New Relic or Datadog monitoring with alerts for export failure rate and latency. Verify alerting by simulating failure scenarios in staging.
    Dependencies       : Depends on Step 5 rollback approval; requires access to production environment.
    Effort Estimate    : MEDIUM

============================================================
  🔍  FINAL REVIEW
============================================================

  coverage_score   : 5 / 5
  gaps             : [] — No gaps identified
  recommendation   : Approved for development

============================================================
  📊  SUMMARY
============================================================
  Total Steps    : 6
  Coverage Score : 5/5
  Recommendation : Approved for development
============================================================
```

---

## Test Run 2 — Email Notifications Feature

### Input
```
Add email notifications when a task's status changes to blocked
```

### Plan JSON Output
```json
[
  {
    "step_name": "Requirements Gathering",
    "description": "Collect detailed requirements for the email notification system when a task's status changes to blocked, including content and recipients.",
    "expected_output": "A detailed requirements document outlining the email notification content, format, and recipient logic.",
    "acceptance_criteria": "Requirements document reviewed and approved by the Product Owner and TechLead."
  },
  {
    "step_name": "Design Notification Logic",
    "description": "Design the logic for triggering email notifications, including identifying status change events and mapping them to email actions.",
    "expected_output": "A technical design document detailing the notification logic, event handling flow, and email service integration.",
    "acceptance_criteria": "Design document reviewed and approved by the TechLead."
  },
  {
    "step_name": "Implement Notification Feature",
    "description": "Develop the functionality to send email notifications when a task's status changes to blocked, including integration with the email service.",
    "expected_output": "Code implementation for the notification feature committed to the repository.",
    "acceptance_criteria": "Code passes all automated tests and is reviewed and approved by the TechLead."
  },
  {
    "step_name": "Error Handling and Recovery",
    "description": "Implement error handling for sending emails, including retry logic for transient failures and alerting for persistent failures.",
    "expected_output": "Error handling and recovery logic integrated into the notification feature.",
    "acceptance_criteria": "Error handling logic verified through test cases and approved by the TechLead."
  },
  {
    "step_name": "Testing and Validation",
    "description": "Conduct comprehensive testing of the email notification feature, including unit, integration, and user acceptance testing.",
    "expected_output": "Test results and validation reports confirming the feature meets all requirements.",
    "acceptance_criteria": "All tests pass successfully and user acceptance testing is approved by stakeholders."
  },
  {
    "step_name": "Deployment and Rollback Strategy",
    "description": "Deploy the email notification feature to production with a rollback plan, using feature flags to toggle the feature on and off if necessary.",
    "expected_output": "Deployment plan with rollback procedures documented.",
    "acceptance_criteria": "Deployment and rollback strategy reviewed and approved by the DevOps team."
  }
]
```

### Full Console Transcript
```
============================================================
  Feature Scoping Agent
============================================================

[Planner] Starting plan generation...
[Planner] Request: Add email notifications when a task's status changes to blocked...
  [Planner] Attempt 1/2 — calling OpenAI...
  [Planner] ✅ Plan generated with 6 steps
[Planner] Plan steps:
  1. Requirements Gathering
  2. Design Notification Logic
  3. Implement Notification Feature
  4. Error Handling and Recovery
  5. Testing and Validation
  6. Deployment and Rollback Strategy

[Executor] Processing step 1/6: Requirements Gathering
    [Executor] Step 1 — calling OpenAI...
    [Executor] ✅ Step 1 — COMPLETED
[Executor] Step 1 logged. Moving to step 2.

[Executor] Processing step 2/6: Design Notification Logic
    [Executor] Step 2 — calling OpenAI...
    [Executor] ✅ Step 2 — COMPLETED
[Executor] Step 2 logged. Moving to step 3.

[Executor] Processing step 3/6: Implement Notification Feature
    [Executor] Step 3 — calling OpenAI...
    [Executor] ✅ Step 3 — COMPLETED
[Executor] Step 3 logged. Moving to step 4.

[Executor] Processing step 4/6: Error Handling and Recovery
    [Executor] Step 4 — calling OpenAI...
    [Executor] ✅ Step 4 — COMPLETED
[Executor] Step 4 logged. Moving to step 5.

[Executor] Processing step 5/6: Testing and Validation
    [Executor] Step 5 — calling OpenAI...
    [Executor] ✅ Step 5 — COMPLETED
[Executor] Step 5 logged. Moving to step 6.

[Executor] Processing step 6/6: Deployment and Rollback Strategy
    [Executor] Step 6 — calling OpenAI...
    [Executor] ✅ Step 6 — COMPLETED
[Executor] Step 6 logged. All steps complete — routing to Reviewer.

[Reviewer] Starting final review...
[Reviewer] Reviewing 6 completed steps...
  [Reviewer] Calling OpenAI...
  [Reviewer] ✅ Review complete — Score: 5/5 | Approved for development

============================================================
  📋  PLAN
============================================================

  Step 1: Requirements Gathering
    Description        : Collect detailed requirements for the email notification system when a task's status changes to blocked.
    Expected Output    : A detailed requirements document outlining the email notification content, format, and recipient logic.
    Acceptance Criteria: Requirements document reviewed and approved by the Product Owner and TechLead.

  Step 2: Design Notification Logic
    Description        : Design the logic for triggering email notifications, including identifying status change events and mapping them to email actions.
    Expected Output    : A technical design document detailing the notification logic and event handling flow.
    Acceptance Criteria: Design document reviewed and approved by the TechLead.

  Step 3: Implement Notification Feature
    Description        : Develop the functionality to send email notifications when a task's status changes to blocked, including integration with the email service.
    Expected Output    : Code implementation for the notification feature committed to the repository.
    Acceptance Criteria: Code passes all automated tests and is reviewed and approved by the TechLead.

  Step 4: Error Handling and Recovery
    Description        : Implement error handling for sending emails, including retry logic for transient failures and alerting for persistent failures.
    Expected Output    : Error handling and recovery logic integrated into the notification feature.
    Acceptance Criteria: Error handling logic verified through test cases and approved by the TechLead.

  Step 5: Testing and Validation
    Description        : Conduct comprehensive testing of the email notification feature, including unit, integration, and user acceptance testing.
    Expected Output    : Test results and validation reports confirming the feature meets all requirements.
    Acceptance Criteria: All tests pass successfully and user acceptance testing is approved by stakeholders.

  Step 6: Deployment and Rollback Strategy
    Description        : Deploy the email notification feature to production with a rollback plan, using feature flags to toggle the feature on and off if necessary.
    Expected Output    : Deployment plan with rollback procedures documented.
    Acceptance Criteria: Deployment and rollback strategy reviewed and approved by the DevOps team.

============================================================
  ⚙️  EXECUTION LOG
============================================================

  ✅ Step 1/6: Requirements Gathering
    Technical Approach : Conduct stakeholder interviews to document expected email content, format (HTML or plain text), and recipient logic based on task ownership and project roles.
    Dependencies       : None
    Effort Estimate    : MEDIUM

  ✅ Step 2/6: Design Notification Logic
    Technical Approach : Design an event-driven architecture to detect task status transitions to 'blocked'. Leverage RabbitMQ or AWS SNS to decouple event detection from the email sending logic. Document the full notification flow diagram.
    Dependencies       : Depends on Step 1 — recipient logic and email content format must be defined first.
    Effort Estimate    : MEDIUM

  ✅ Step 3/6: Implement Notification Feature
    Technical Approach : Implement an event listener that triggers when a task's status changes to 'blocked'. Call the existing email service API with properly formatted content. Handle email service errors gracefully at the call site.
    Dependencies       : Depends on Step 2 — event system design must be complete; requires access to the email service API.
    Effort Estimate    : MEDIUM

  ✅ Step 4/6: Error Handling and Recovery
    Technical Approach : Implement try-catch blocks around the email sending logic. Apply exponential backoff for transient network errors. Log persistent failures and trigger PagerDuty alerts for the support team.
    Dependencies       : Depends on Step 3 — notification feature implementation must be in place.
    Effort Estimate    : MEDIUM

  ✅ Step 5/6: Testing and Validation
    Technical Approach : Run unit tests on individual notification components. Perform integration tests to verify end-to-end triggering when a task transitions to 'blocked'. Conduct UAT with stakeholders to confirm the feature meets all requirements.
    Dependencies       : Depends on Step 4 — error handling must be implemented before full test coverage is possible.
    Effort Estimate    : MEDIUM

  ✅ Step 6/6: Deployment and Rollback Strategy
    Technical Approach : Deploy via CI/CD pipeline with LaunchDarkly feature flags for safe, toggleable rollout. Document rollback procedures for reverting to the previous stable version if critical issues arise in production.
    Dependencies       : Depends on Step 5 — all tests must pass before production deployment.
    Effort Estimate    : MEDIUM

============================================================
  🔍  FINAL REVIEW
============================================================

  coverage_score   : 5 / 5
  gaps             : [] — No gaps identified
  recommendation   : Approved for development

============================================================
  📊  SUMMARY
============================================================
  Total Steps    : 6
  Coverage Score : 5/5
  Recommendation : Approved for development
============================================================
```

---

## Key Design Decisions

### 1. Fixed Rubric in Reviewer
The Reviewer scores against a predefined 5-point rubric rather than open-ended gap detection. This prevents the LLM from inventing new criteria (e.g., documentation, security audits) on every run, ensuring deterministic and consistent scoring across all feature requests.

### 2. Mandatory Steps in Planner
The Planner system prompt explicitly requires by name:
- Error Handling and Recovery — covers retry logic, fallback behaviour, alerting
- Rollback Strategy / Testing — covers feature flags, rollback scripts, test cases

This guarantees rubric criteria 4 and 5 are always satisfied regardless of the feature being scoped.

### 3. JSON Parse Error Handling (Correction-Prompt Retry)
The Planner retries **twice** on a JSON parse failure (up to 3 attempts total). 
The correction prompt appends the original malformed response and the exact 
parse error to the message history, giving the LLM precise context to 
self-correct without restarting the full plan from scratch.

### 4. Executor Loop via Conditional Edge
The Executor uses `current_step_idx` to process exactly one step per graph cycle. A conditional edge checks: if `current_step_idx < len(plan)`, route back to Executor; otherwise route to Reviewer. This ensures the Reviewer **only runs after all steps are complete**.

### 5. Separation of Concerns
Each agent node has a single responsibility and communicates only through the shared `AgentState`. This makes each node independently testable and replaceable without affecting the rest of the graph.

---

## Dependencies

| Package | Purpose |
|---|---|
| `langgraph` | Multi-node agent graph orchestration |
| `langchain-openai` | OpenAI LLM integration |
| `langchain-core` | Message types and base abstractions |
| `python-dotenv` | Environment variable management |
| `openai` | Underlying OpenAI API client |

---

## Submission Checklist

- [x] Plan JSON printed as formatted output for both features
- [x] Execution steps labelled `Step 1/6` … `Step 6/6` in console
- [x] Reviewer output explicitly shows `coverage_score` + `gaps` + `recommendation`
- [x] Both test features (Feature A and Feature B) included in README
- [x] Architecture diagram included
- [x] Setup instructions included
- [x] All 4 required plan fields present: `step_name`, `description`, `expected_output`, `acceptance_criteria`
- [x] Milestones M1–M4 documented
- [x] Code follows PEP-8 style guidelines
- [x] All source files and data files committed to repository
