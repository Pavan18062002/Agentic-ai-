# Assignment 10 — Unified Engineering Assistant (Capstone)

## Overview
This project implements a Unified Engineering Assistant with a LangGraph supervisor that routes each query to one of three FastMCP tools:
- `rag_search(query: str)` — FAISS knowledge-base retrieval
- `db_query(question: str)` — project database query
- `get_session_history(thread_id: str)` — session memory recap

The supervisor classifies queries into `rag`, `db`, `memory`, or `FINISH` and persists session history in a disk-backed store.

## Setup
1. Create a local Python virtual environment:
   ```bash
   python -m venv .venv
   ```
2. Activate it:
   - PowerShell:
     ```powershell
     .\.venv\Scripts\Activate.ps1
     ```
   - Bash:
     ```bash
     source .venv/bin/activate
     ```
3. Install dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```
4. Create a `.env` file from `.env.example` and add your OpenAI key.
5. Build the FAISS index:
   ```bash
   python -m scripts.rebuild_faiss
   ```
6. Seed the database:
   ```bash
   python -m scripts.seed_db
   ```
7. Run the sample 4-query session:
   ```bash
   python main.py
   ```

You can also run the helper script on Windows PowerShell:
```powershell
./run.ps1
```
Or on macOS/Linux:
```bash
./run.sh
```

## Architecture

![Architecture Diagram](docs/architecture.svg)

### Component Overview

The system consists of **5 core components**:

1. **LangGraph Supervisor** — Routes each query using state-based conditional logic
   - Classifies queries into categories: `rag`, `db`, `memory`, or `FINISH`
   - Uses `MemorySaver` checkpoint for persistent session management
   - Maintains conversation state across multiple turns with the same `thread_id`

2. **FastMCP Server** — Exposes three tools for the supervisor to call:
   - `rag_search(query: str)` — Retrieves top 3 FAISS results formatted with sources
   - `db_query(question: str)` — Queries SQLite project database via LangChain SQL agent
   - `get_session_history(thread_id: str)` — Returns formatted recap of prior queries in session

3. **FAISS Index** (`faiss_index/` directory)
   - Stores embedded engineering knowledge (concepts, best practices, architecture patterns)
   - Built from seed documents via `scripts/rebuild_faiss.py`
   - Similarity search returns top 3 matching chunks with source attribution

4. **SQLite Database** (`project_management.db`)
   - Stores project data: tasks, incidents, team members, story points, sprint status
   - Seeded via `scripts/seed_db.py` with sample engineering team data
   - Queried by LangChain SQL agent for structured data retrieval

5. **Session Store** (`session_store` in-memory dict + disk persistence)
   - Tracks conversation history per `thread_id`
   - Each turn records: query, worker type, and summary
   - Enables "memory" worker to recap prior questions

### Data Flow

```
User Query
    ↓
LangGraph Supervisor (route_query node)
    ↓
    ├→ RAG Worker (calls rag_search via FastMCP)
    │  ↓
    │  FAISS Index
    │
    ├→ DB Worker (calls db_query via FastMCP)
    │  ↓
    │  SQLite Database
    │
    └→ Memory Worker (calls get_session_history via FastMCP)
       ↓
       Session Store (disk-backed JSON)
    ↓
execute_worker node (updates session history)
    ↓
Response + Updated Session History (persisted to disk)

## File Structure

- `main.py` — entrypoint and sample 4-query runner
- `mcp_server.py` — FastMCP tools, FAISS loader, session runner
- `graphs/assistant_graph.py` — LangGraph supervisor graph definition
- `nodes/supervisor.py` — routing and worker execution logic
- `services/faiss_store.py` — custom FAISS wrapper and persistence
- `services/session_store.py` — disk-backed session history store
- `scripts/rebuild_faiss.py` — rebuilds the FAISS index
- `scripts/seed_db.py` — recreates the SQLite sample database
- `requirements.txt` — pinned dependency set
- `run.sh` / `run.ps1` — convenient evaluator-friendly commands
- `docs/architecture.svg` — architecture diagram

## Sample 4-query session

The following transcript demonstrates the full supervisor routing and session memory capabilities:

### Query 1 → RAG Worker
**Question:** "What is the difference between microservices and a monolith?"
- **Routing Decision:** Architecture keyword detected → RAG
- **Response:** Returns 3 FAISS results with sources (Architecture Patterns, Microservices vs Monolith, etc.)
- **Session Update:** Entry added: "Query 1: 'What is the difference between microservices and a monolith?' — answered via knowledge base."

### Query 2 → DB Worker
**Question:** "Which of our tasks are currently blocked?"
- **Routing Decision:** Keywords `tasks`, `blocked` detected → DB
- **Response:** Queries project_management.db, returns blocked task list from SQLite
- **Session Update:** Entry added: "Query 2: 'Which of our tasks are currently blocked?' — answered via project database."

### Query 3 → Memory Worker
**Question:** "What have I asked you so far?"
- **Routing Decision:** Memory trigger keyword `so far` detected → Memory
- **Response:** Returns session history recap:
  ```
  Session history (2 queries):
  1. What is the difference between microservices and a monolith? — answered via knowledge base.
  2. Which of our tasks are currently blocked? — answered via project database.
  ```
- **Validation:** Query 3 correctly references topics from Queries 1 and 2 ("microservices", "blocked")

### Query 4 → RAG Worker (Ambiguous Query)
**Question:** "Based on our conversation, are there DevOps best practices I should apply to the blocked tasks?"
- **Routing Decision:** 
  - Keywords detected: `best practices` (knowledge_score=1), `DevOps` (knowledge_score=2), `blocked` (data_score=1), `tasks` (data_score=2)
  - When both scores are > 0, supervisor defaults to RAG (prioritizes knowledge base over database)
  - Rationale: The query seeks engineering guidance (DevOps best practices) with task context as reference
- **Response:** Returns 3 FAISS results on DevOps practices and architecture patterns
- **Routing Logic:** See `nodes/supervisor.py` lines 60–73 for inline documentation

## Routing Logic Documentation

The supervisor uses signal-based classification to route queries:

```python
# Memory queries: explicit patterns like "what have i asked", "recap", "earlier"
if "so far" in query.lower() or "what have i asked" in query.lower():
    route = "memory"

# Finish signals: exact matches for conversation end
elif query.lower().strip() in {"done", "thanks", "finished"}:
    route = "FINISH"

# Knowledge queries: keywords like "best practice", "microservices", "architecture"
# Data queries: keywords like "task", "blocked", "incident", "status"
# Scoring: if both present → RAG (knowledge) wins; if only data → DB; else RAG
```

This approach ensures:
- Clear memory queries are handled by session recall
- Data-specific questions reach SQLite
- Ambiguous/hybrid queries (like Query 4) default to knowledge retrieval with task context understood

## Notes

- `OPENAI_API_KEY` is loaded from `.env`.
- The sample session uses a fresh `thread_id` each run so it performs exactly four turns.
- `requirements.txt` pins `langgraph`, `langchain-core`, `langsmith`, `fastmcp`, `faiss-cpu`, and other assignment-specific packages.

## Sample Run Output

```
>>> python main.py
=== Sample session complete ===

--- Response 1 ---
Result 1 (Source: DevOps Best Practices): DevOps best practices include infrastructure as code, continuous integration, observability, and small incremental deployments.
Result 2 (Source: Architecture Patterns): Architecture patterns such as event-driven services, layered architecture, and service mesh design help engineering teams build scalable and maintainable systems.
Result 3 (Source: Trunk-based Development): Trunk-based development encourages developers to commit to a shared main branch frequently. This reduces merge conflicts and improves release flow.

--- Response 2 ---
Blocked tasks:
1: Deploy service monitoring (status=in progress)
3: Write API docs (status=blocked)

--- Response 3 ---
Session history (2 queries):
1. What is the difference between microservices and a monolith? — answered via knowledge base.
2. Which of our tasks are currently blocked? — answered via project database.

--- Response 4 ---
Result 1 (Source: Architecture Patterns): Architecture patterns such as event-driven services, layered architecture, and service mesh design help engineering teams build scalable and maintainable systems.
Result 2 (Source: Microservices vs Monolith): A monolith uses a single deployable application binary or process; microservices split architecture into many small services that can be developed, deployed, and scaled independently.
Result 3 (Source: Trunk-based Development): Trunk-based development encourages developers to commit to a shared main branch frequently. This reduces merge conflicts and improves release flow.
```

## Testing

Run the integration test to validate Query 3 session recap:

```bash
pytest -v tests/test_integration.py
```

Expected output:
```
tests/test_integration.py::test_sample_session_recaps_queries PASSED [100%]
```

This test verifies that Query 3's memory recap includes topics from Queries 1 and 2 ("microservices" and "blocked").
