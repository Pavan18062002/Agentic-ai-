# Assignment 01 — Developer Assist Agent

**Pattern:** ReAct (Thought → Action → Observation loop)  
**Stack:** Python · LangGraph · OpenAI (`gpt-4o-mini`) · 3 tools  
**Marks:** 10

---

## Setup

```bash
# 1. Install dependencies (requires Python 3.9+)
pip install -r requirements.txt

# 2. Copy .env.example to .env and fill in your key
#    cp .env.example .env          # Linux / macOS
#    copy .env.example .env        # Windows
#    Then edit .env: OPENAI_API_KEY=sk-your-key-here

# 3. Run
python agent.py
```

---

## Architecture Diagram

```
User Query
    │
    ▼
┌─────────────┐
│  llm_node   │  ← Generates: Thought + Action + Action Input
│  (ReAct LLM)│     OR: Thought + Final Answer
└──────┬──────┘
       │
       │  should_continue()
       ├─── "tool"  ──────────────────────────────────────────┐
       │                                                       │
       │  "end" (Final Answer set OR iteration_count >= 6)    │
       ▼                                                       ▼
     [END]                                          ┌──────────────────┐
                                                    │  tool_dispatcher │
                                                    │  (routes to one  │
                                                    │   of 3 tools)    │
                                                    └────────┬─────────┘
                                                             │
                                      ┌──────────────────────┼──────────────────────┐
                                      ▼                       ▼                      ▼
                              story_estimator      tech_stack_advisor         doc_summariser
                              (Fibonacci SP         (2-3 framework             (3 bullet
                               + rationale)          recommendations)           points)
                                                             │
                                                             └──── Observation written to state
                                                                         │
                                                                         └──► back to llm_node
```

**State fields:**
| Field | Type | Purpose |
|-------|------|---------|
| `query` | `str` | Original user question |
| `thoughts` | `list[str]` | Accumulated Thought steps |
| `actions` | `list[str]` | Tool names chosen |
| `action_inputs` | `list[str]` | Inputs passed to tools |
| `observations` | `list[str]` | Tool return values |
| `final_answer` | `Optional[str]` | Set when reasoning complete |
| `iteration_count` | `int` | Loop depth counter (max 6) |

---

## Tools

| Tool | Input | Output |
|------|-------|--------|
| `story_estimator(description)` | Feature description | Fibonacci estimate (1/2/3/5/8/13) + 2-sentence rationale |
| `tech_stack_advisor(requirements)` | Technical requirements | 2–3 tool/framework recommendations with 1-line reason each |
| `doc_summariser(text)` | Any documentation text | Exactly 3 bullet points |

---

## Sample Run Transcripts

### Query 1 — `story_estimator`
> "Estimate the effort for adding a CSV export feature to the admin dashboard"

```
==============================================================
  ITERATION 1
==============================================================
Thought: I need to estimate the story points for the CSV export feature based on its description.
Action: story_estimator
Action Input: "Add a CSV export feature to the admin dashboard"
Observation: 5 points — The complexity lies in implementing the CSV export functionality and
ensuring it handles various data formats correctly. There is a moderate risk associated with
data integrity and performance during the export process.

==============================================================
  ITERATION 2
==============================================================
Thought: I have the story points estimation for the CSV export feature, which is 5 points.
Now I can provide a final answer.
Final Answer: The effort for adding a CSV export feature to the admin dashboard is estimated
at 5 story points. This considers the complexity of handling various data formats and moderate
risks related to data integrity and performance during the export process.
```

---

### Query 2 — `tech_stack_advisor`
> "What stack should I use to build a real-time notification system?"

```
==============================================================
  ITERATION 1
==============================================================
Thought: To recommend the best tech stack for a real-time notification system, I will identify
suitable frameworks and tools commonly used for such applications.
Action: tech_stack_advisor
Action Input: "real-time notification system"
Observation: Apache Kafka — provides a distributed streaming platform for handling real-time
data feeds efficiently.
Redis — in-memory data structure store allowing low-latency message delivery and pub/sub.
WebSocket — enables full-duplex communication channels over a single TCP connection.

==============================================================
  ITERATION 2
==============================================================
Thought: I have the recommended tech stack components. Now I can summarise into a final answer.
Final Answer: To build a real-time notification system, use:
1. Apache Kafka — distributed streaming for real-time data feeds.
2. Redis — low-latency pub/sub message delivery.
3. WebSocket — full-duplex TCP communication for real-time updates.
```

---

### Query 3 — `doc_summariser`
> "Summarise this doc: LangGraph is a library for building stateful, multi-actor applications…"

```
==============================================================
  ITERATION 1
==============================================================
Thought: I need to summarise the provided documentation about LangGraph into three bullet points.
Action: doc_summariser
Action Input: "LangGraph is a library for building stateful, multi-actor applications with LLMs..."
Observation:
• LangGraph is a library designed for creating stateful, multi-actor applications using LLMs,
  built on LangChain.
• It enhances the LangChain Expression Language by enabling coordination of multiple chains or
  actors in a cyclic computation process.
• Aimed at production use, LangGraph offers detailed control over application flow and state,
  facilitating the development of dependable agentic systems.

==============================================================
  ITERATION 2
==============================================================
Thought: I have summarised the documentation. Now I can provide the final answer.
Final Answer:
• LangGraph is a library for stateful, multi-actor LLM applications built on LangChain.
• It enables cyclic coordination of multiple chains or actors across computation steps.
• Built for production use, it provides fine-grained control over flow and state for reliable agentic systems.
```

---

### Query 4 — `tech_stack_advisor` + `story_estimator` (both tools in sequence)
> "I need to add OAuth login — what tech should I use and how much effort will it take?"

```
==============================================================
  ITERATION 1
==============================================================
Thought: I need to recommend frameworks for OAuth login and estimate the effort.
I will first get the tech stack recommendation.
Action: tech_stack_advisor
Action Input: "OAuth login implementation"
Observation: Auth0 — comprehensive and easy-to-implement OAuth solution with extensive docs.
Spring Security — robust OAuth 2.0 support, integrates seamlessly with Java applications.
Firebase Authentication — simplifies OAuth login with built-in multi-provider support.

==============================================================
  ITERATION 2
==============================================================
Thought: I have the tech recommendations. Now I need to estimate the story points.
Action: story_estimator
Action Input: "Implement OAuth login feature"
Observation: 5 points — Moderate complexity due to integration with third-party authentication
providers and handling various user scenarios. Risk in secure token management and OAuth compliance.

==============================================================
  ITERATION 3
==============================================================
Thought: I have both recommendations and the effort estimate. I can now provide the final answer.
Final Answer: To implement OAuth login:
Tech stack: Auth0 (easiest), Spring Security (Java), or Firebase Authentication (multi-provider).
Effort: 5 story points — moderate complexity for third-party integration and secure token management.
```

---

### Query 5 — Guard triggered (`max_iterations=2`)
> "Recommend a stack for a real-time chat app, estimate the story points, and also summarise the LangGraph docs for me."
> *(run with `max_iterations=2` to force the guard to fire)*

```
##############################################################
  GUARD TEST (max_iterations=2)
##############################################################

##############################################################
  QUERY: Recommend a stack for a real-time chat app, estimate the story points,
         and also summarise the LangGraph docs for me.
##############################################################

==============================================================
  ITERATION 1
==============================================================
Thought: This query requires three tools. I will start with the tech stack recommendation.
Action: tech_stack_advisor
Action Input: "real-time chat application"
Observation: WebSocket — enables persistent, full-duplex connections required for live chat.
Redis — in-memory pub/sub broker for distributing messages across server instances.
Node.js — event-driven runtime ideal for handling thousands of concurrent connections.

==============================================================
  ITERATION 2
==============================================================
Thought: I have the stack recommendation. I still need story points and a doc summary,
but I have reached the maximum number of iterations allowed (2).
Final Answer: Iteration limit reached. Summary of findings: WebSocket — enables persistent,
full-duplex connections required for live chat. Redis — in-memory pub/sub broker for
distributing messages across server instances. Node.js — event-driven runtime ideal for
handling thousands of concurrent connections.

──────────────────────────────────────────────────────────────
FINAL ANSWER:
Iteration limit reached. Summary of findings: WebSocket — enables persistent, full-duplex
connections required for live chat. Redis — in-memory pub/sub broker for distributing
messages across server instances. Node.js — event-driven runtime ideal for handling
thousands of concurrent connections.
──────────────────────────────────────────────────────────────
```

---

## Iteration Guard

If the agent has not reached a `Final Answer` after **N tool calls** (default `max_iterations=6`), it stops and returns:
```
Iteration limit reached. Summary of findings: <joined observations>
```
The guard is enforced inside `llm_node`. Before issuing another tool call, `llm_node` checks whether the current iteration index has reached the limit:
```python
# iteration_count has not yet been incremented at this point in llm_node.
# When iteration_count == max_iterations - 1, this is the Nth LLM call —
# stop immediately and return a best-effort answer from accumulated observations.
if final_m or state["iteration_count"] >= state["max_iterations"] - 1:
    answer = final_m.group(1).strip() if final_m else (
        "Iteration limit reached. Summary of findings: "
        + " | ".join(state["observations"])
    )
    return {"final_answer": answer}
```
`run_agent` accepts an optional `max_iterations` parameter (default `6`) so the limit can be adjusted for testing — as demonstrated by Query 5 above which uses `max_iterations=2`.
