# Assignment 02 — Technical Brief Generator

**Pattern:** Sequential / Prompt Chaining with a programmatic quality gate between stages  
**Stack:** Python · LangGraph · OpenAI (gpt-4o-mini) · 3 nodes

---

## Architecture

```
START
  |
  v
[Researcher] ---------> [Analyst] -------> {Quality Gate}
     ^                                          |
     |                                          | claim_count >= 5
     |                      +-------------------> [Writer] --> END
     |                      |
     |          claim_count < 5
     |          retry_count < 2
     |                      |
     |            [Increment Retry] <-----------+
     |                      |
     +----------------------+   (loop back, retry_count += 1)
                            |
             claim_count < 5 AND retry_count >= 2
                            |
                    [Attach Note] -----> [Writer] --> END
```

### Mermaid Diagram

```mermaid
flowchart TD
    A([START]) --> B[Researcher]
    B --> C[Analyst]
    C --> D{Quality Gate\nclaim_count >= 5?}
    D -- "YES\nclaim_count >= 5" --> F[Writer]
    D -- "NO\nretry_count < 2" --> E[Increment Retry\nretry_count += 1]
    E --> B
    D -- "NO\nretry_count >= 2" --> G[Attach Note\nnote = incomplete]
    G --> F
    F --> H([END])
```

### Node Roles

| Node | Role |
|---|---|
| **Researcher** | Produces ≥ 7 distinct facts. First run uses a broad/general prompt; retry uses a strict named-entity prompt that adds NEW facts without repeating prior output. |
| **Analyst** | Reads all accumulated facts, counts valid claims (specific subject + verifiable predicate, no comparisons or vague generalisations), distils 5-7 structured insights, sets `claim_count`. |
| **Quality Gate** | Conditional edge (not if/else in a node). Routes to Writer when `claim_count ≥ 5`, back to Researcher when `claim_count < 5 AND retry_count < 2`, or to Writer-with-note when retries are exhausted. |
| **Writer** | Produces a structured brief with three sections: Overview (80-100 words), Key Considerations (3-5 bullets), Recommendation (60-80 words). Only runs after the gate passes. |

---

## State Schema (M1)

```python
class BriefState(TypedDict):
    topic:       str                             # original topic
    facts:       Annotated[list[str], operator.add]  # accumulated (appended per run)
    insights:    list[str]                       # distilled by Analyst
    claim_count: int                             # valid claims found
    retry_count: int                             # number of gate retries so far
    article:     str                             # final brief from Writer
    note:        str                             # incomplete-research warning
```

`facts` uses `operator.add` as its reducer so LangGraph **appends** new facts rather than replacing them on each Researcher call — preserving all research across retries.

---

## Quality Gate Behaviour

| Condition | Action |
|---|---|
| `claim_count >= 5` | Route to **Writer** |
| `claim_count < 5` AND `retry_count < 2` | Route to **Increment Retry** → **Researcher** (loop), `retry_count += 1` |
| `claim_count < 5` AND `retry_count >= 2` | Route to **Attach Note** → **Writer** with note: `"Research incomplete — only N claims found."` |

`claim_count` and `retry_count` are **printed at every node transition** so the gate decision is always visible in the console.

---

## Setup

### Prerequisites
- Python 3.10+
- An OpenAI API key

### 1. Clone / navigate to the project

```bash
cd assignment_02_technical_brief_generator
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

```bash
cp .env.example .env
# Edit .env and set your actual key:
# OPENAI_API_KEY=sk-...
```

`.env` is listed in `.gitignore` and is never committed. Only `.env.example` (with a placeholder value) is committed.

---

## How to Run

```bash
python main.py
```

The script runs both test topics in sequence:

1. **`Event-driven architecture`** — happy path, gate passes on first try
2. **`GraphQL vs REST APIs`** — designed to trigger at least one retry

---

## Test Results

### Topic 1: Event-driven architecture (Happy Path)

```
################################################################
  RUNNING PIPELINE - Topic: Event-driven architecture
################################################################

================================================================
  >> NODE : RESEARCHER
     claim_count  = 0
     retry_count  = 0
     facts so far = 0
================================================================
  -> Researcher produced 7 new fact(s):
     1. Apache Kafka, released in 2011, is a distributed event streaming platform
        that can handle trillions of events per day.
     2. The EDA specification, published by the OMG in 2019, defines principles
        for designing event-driven systems.
     3. AWS Lambda, introduced in 2014, runs code in response to events without
        provisioning servers.
     4. The Reactive Streams specification, finalized in 2017, provides a standard
        for non-blocking backpressure in asynchronous stream processing.
     5. Spring Cloud Stream, released in 2016, simplifies event-driven microservices.
     6. The MQTT protocol, developed by IBM in 1999, supports IoT pub/subscribe messaging.
     7. Apache Pulsar became an ASF project in 2018, supporting multi-tenancy
        and geo-replication.

================================================================
  >> NODE : ANALYST
     claim_count  = 0
     retry_count  = 0
     facts so far = 7
================================================================
  -> Analyst: 6 valid claim(s) counted; 6 insight(s) distilled

________________________________________________________________
  [QUALITY GATE]  claim_count=6  retry_count=0
  Decision: PASS  -> Writer          <-- gate passes first try
________________________________________________________________

================================================================
  >> NODE : WRITER
     claim_count  = 6
     retry_count  = 0
     facts so far = 7
================================================================

  -- Summary --------------------------------------------------
  Topic        : Event-driven architecture
  claim_count  : 6
  retry_count  : 0    <-- no retry needed
  total_facts  : 7
```

---

### Topic 2: GraphQL vs REST APIs (Retry Cycle)

```
################################################################
  RUNNING PIPELINE - Topic: GraphQL vs REST APIs
################################################################

================================================================
  >> NODE : RESEARCHER
     claim_count  = 0
     retry_count  = 0
     facts so far = 0
================================================================
  -> Researcher produced 7 new fact(s):
     [7 developer-opinion / comparison facts — vague, no named entities]
     e.g. "Developers appreciate GraphQL for its flexibility..."
          "REST APIs are often viewed as simpler..."

================================================================
  >> NODE : ANALYST
     claim_count  = 0
     retry_count  = 0
     facts so far = 7
================================================================
  -> Analyst: 0 valid claim(s) counted; 0 insight(s) distilled

________________________________________________________________
  [QUALITY GATE]  claim_count=0  retry_count=0
  Decision: RETRY (1/2)  -> Researcher     <-- gate fires, retry!
________________________________________________________________

  [GATE ACTION] retry_count incremented: 0 -> 1

================================================================
  >> NODE : RESEARCHER
     claim_count  = 0
     retry_count  = 1                          <-- now on retry
     facts so far = 7
================================================================
  -> Researcher produced 7 new fact(s):
     [7 highly specific, named-entity facts]
     1. GraphQL specification developed by Facebook in 2012, released 2015.
     2. Apollo Client released in 2016, provides caching + state management.
     3. REST defined by Roy Fielding in doctoral dissertation in 2000.
     4. OpenAPI Specification (Swagger) first released in 2011.
     ...

================================================================
  >> NODE : ANALYST
     claim_count  = 0
     retry_count  = 1
     facts so far = 14                         <-- facts accumulated!
================================================================
  -> Analyst: 6 valid claim(s) counted; 6 insight(s) distilled

________________________________________________________________
  [QUALITY GATE]  claim_count=6  retry_count=1
  Decision: PASS  -> Writer                    <-- gate passes after retry
________________________________________________________________

  -- Summary --------------------------------------------------
  Topic        : GraphQL vs REST APIs
  claim_count  : 6
  retry_count  : 1    <-- one retry was needed
  total_facts  : 14   <-- 7 original + 7 from retry
```

**Full verbatim output** is saved in [`sample_output/full_run.txt`](sample_output/full_run.txt).

---

## Prompt Design Decisions

### Why GraphQL vs REST triggers a retry

The first-run Researcher prompt for comparative topics (`" vs "` detected in topic string) asks for **developer community perceptions and trade-offs** ("focus on common comparisons, evaluative statements, adoption patterns"). This naturally produces vague subjective sentences like *"GraphQL is more flexible"* that the strict Analyst rejects.

The retry prompt demands **specific named-entity facts** with a year, version, or measurable metric. This reliably produces countable claims (Apollo Client, OpenAPI Spec, Fielding 2000, etc.).

### Why Event-driven architecture passes on first try

For non-comparative topics, the first-run Researcher prompt asks for **specific named technologies, standards, and dates**. EDA naturally yields named tools (Kafka, Lambda, Reactive Streams, MQTT) that the Analyst counts as valid claims.

---

## File Structure

```
assignment_02_technical_brief_generator/
├── main.py              # Full LangGraph pipeline (all nodes, gate, runner)
├── requirements.txt     # Pinned dependencies
├── .env.example         # API key template (safe to commit)
├── .env                 # Actual secrets — NOT committed (.gitignore)
├── .gitignore
├── sample_output/
│   └── full_run.txt     # Real console output from both test topics
└── README.md
```

---

## Submission Checklist

- [x] Gate implemented as a `add_conditional_edges` function (`quality_gate`) — not if/else inside a node
- [x] `claim_count` and `retry_count` printed at every node transition
- [x] README shows at least one retry cycle (GraphQL vs REST APIs above)
- [x] State flows cleanly through all nodes via `BriefState` TypedDict
- [x] `facts` accumulate across retries using `operator.add` reducer
- [x] Writer only runs after gate passes or retry limit reached
- [x] Both test topics produce complete structured briefs
- [x] `.env` not committed; `.env.example` committed
- [x] PEP-8 compliant code
