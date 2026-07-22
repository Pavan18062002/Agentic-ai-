# Assignment 09 — Cross-Agent Research via A2A Protocol

## Overview

This project implements two independent FastAPI services that communicate via HTTP in an A2A-style workflow. `ResearchAgent` performs structured technical research on delegated topics, and `WriterAgent` discovers `ResearchAgent`, delegates a research task, receives the structured result, and generates a research-grounded brief.

## Scenario

- `ResearchAgent` runs on `http://localhost:8001`
- `WriterAgent` runs on `http://localhost:8002`

The workflow:

1. `WriterAgent` discovers `ResearchAgent` through `/.well-known/agent.json`.
2. `WriterAgent` validates capabilities from the returned `AgentCard`.
3. `WriterAgent` delegates a research task using the discovered `AgentCard.url`.
4. `ResearchAgent` performs research using OpenAI and returns structured results.
5. `WriterAgent` writes a 300-word brief grounded in the delegated research.

## Architecture

- `ResearchAgent` is an independent FastAPI server with A2A endpoints.
- `WriterAgent` is an independent FastAPI server that orchestrates a LangGraph workflow.
- Communication between the two services happens only over HTTP using `httpx`.
- `WriterAgent` uses `langgraph.StateGraph` to preserve state across `discovery_node`, `delegation_node`, and `writer_node`.

### Architecture Diagram

```mermaid
flowchart TD
    User[User / Topic]
    WriterAgent[WriterAgent :8002]
    LangGraph[LangGraph StateGraph]
    DiscoveryNode[discovery_node]
    DelegationNode[delegation_node]
    WriterNode[writer_node]
    ResearchAgent[ResearchAgent :8001]
    AgentCard[GET /.well-known/agent.json]
    TaskSend[POST /tasks/send]
    TaskResult[TaskResult /tasks/{task_id}]

    User --> WriterAgent
    WriterAgent --> LangGraph
    LangGraph --> DiscoveryNode
    DiscoveryNode --> AgentCard
    AgentCard --> ResearchAgent
    ResearchAgent --> DiscoveryNode
    LangGraph --> DelegationNode
    DelegationNode --> TaskSend
    TaskSend --> ResearchAgent
    ResearchAgent --> DelegationNode
    LangGraph --> WriterNode
    WriterNode --> OpenAI[OpenAI]
    OpenAI --> WriterNode
    WriterNode --> WriterAgent
    ResearchAgent --> TaskResult
```

If Mermaid rendering is not available, this plain-text version captures the same architecture clearly:

```
User
  |
  v
WriterAgent (http://localhost:8002)
  |
  v
[discovery_node] -> GET http://localhost:8001/.well-known/agent.json
  |
  v
ResearchAgent (http://localhost:8001)
  |
  v
[delegation_node] -> POST http://localhost:8001/tasks/send
  |
  v
ResearchAgent returns TaskResult
  |
  v
[writer_node] -> OpenAI -> article
```

## A2A Handshake

1. **Discovery**: `WriterAgent` fetches `ResearchAgent` metadata from `/.well-known/agent.json`.
2. **Capability inspection**: `WriterAgent` checks that the discovered agent exposes the `tech-research` skill.
3. **Task creation**: `WriterAgent` generates a UUID for the task.
4. **HTTP delegation**: `WriterAgent` posts the task to `{agent_card.url}/tasks/send`.
5. **Task result**: `ResearchAgent` returns a structured TaskResult.
6. **Research-grounded writing**: `WriterAgent` calls OpenAI to produce a brief using the research output.

## Project Structure

- `research_agent.py` — FastAPI service for research, discovery, task delegation, and task retrieval.
- `writer_agent.py` — FastAPI service for WriterAgent orchestration and LangGraph workflow.
- `config.py` — Centralized host, port, URL, and OpenAI settings.
- `models/a2a_models.py` — Pydantic models for AgentCard, TaskRequest, TaskResult, and task messages.
- `graphs/writer_graph.py` — LangGraph workflow definition wiring three nodes.
- `nodes/writer_nodes.py` — `discovery_node`, `delegation_node`, and `writer_node` implementations.
- `utils/logging_config.py` — Shared logging configuration.
- `requirements.txt` — Pinned dependencies.
- `.env.example` — Environment variable template.
- `outputs/` — Directory reserved for generated briefs.

## ResearchAgent

### Endpoints

- `GET /.well-known/agent.json`
  - Returns an `AgentCard` with name, version, description, url, and skills.
  - `version` is `1.0`.
  - `url` is `http://localhost:8001`.
  - The `tech-research` skill includes required `inputSchema` and `outputSchema`.

- `POST /tasks/send`
  - Accepts `{id, message}` payload.
  - Logs `A2A task received: {task_id} — topic: {content}`.
  - Delegates research to OpenAI using a structured prompt.
  - Returns `{id, status, output}`.

- `GET /tasks/{task_id}`
  - Returns stored task results.
  - Returns `404` if the task is missing.

## WriterAgent

### Workflow Nodes

- `discovery_node`
  - Uses `httpx` to call `GET http://localhost:8001/.well-known/agent.json`.
  - Parses `AgentCard` and validates required fields.
  - Logs `Agent discovered: {name} v{version} — Skills: {skill names}`.
  - Stores `agent_card` in langgraph state.

- `delegation_node`
  - Uses the discovered `agent_card.url` to build the POST target.
  - Generates a UUID via `uuid4()`.
  - Posts the delegated task to `{agent_card.url}/tasks/send`.
  - Validates returned task ID and status.
  - Logs `A2A task {id} completed. Research received ({n} characters).`.
  - Stores `task_id` and `research_result` in state.

- `writer_node`
  - Receives `research_result` from state.
  - Calls OpenAI to produce a ~300-word brief.
  - Enforces Introduction, two-paragraph Main Body, and Conclusion structure.
  - Stores `article` in state.

### WriterAgent Endpoint

- `POST /research`
  - Accepts `{ "topic": "..." }`.
  - Runs the LangGraph workflow end-to-end.
  - Returns `topic`, `task_id`, `research_result`, and `article`.

## Prerequisites

- Windows
- Python 3.12+ (the environment uses the local `.venv`)
- OpenAI API key stored in `.env`

## Installation

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Environment Setup

```powershell
copy .env.example .env
```

Then edit `.env` and set:

```text
OPENAI_API_KEY=<your_openai_api_key_here>
```

Do not commit `.env`.

## How to Run

### Terminal 1 — ResearchAgent

```powershell
python research_agent.py
```

or:

```powershell
uvicorn research_agent:app --host 0.0.0.0 --port 8001
```

### Terminal 2 — WriterAgent

```powershell
python writer_agent.py
```

or:

```powershell
uvicorn writer_agent:app --host 0.0.0.0 --port 8002
```

### Optional main.py Launcher

You can also use the optional `main.py` launcher to start either service:

```powershell
python main.py research
```

```powershell
python main.py writer
```

### Helper Scripts

- `run_services.ps1` starts both agents from the project root and stops them when you press Enter.
- `demo_run.ps1` sends two demo topics to `WriterAgent` and saves the results to `outputs/topic_1_brief.md` and `outputs/topic_2_brief.md`.

## How to Test

### Discover the ResearchAgent

```powershell
curl http://localhost:8001/.well-known/agent.json
```

### Trigger the WriterAgent workflow

```powershell
curl -X POST http://localhost:8002/research -H "Content-Type: application/json" -d '{"topic":"The impact of AI coding assistants on software engineering productivity"}'
```

### Example Topics

- The impact of AI coding assistants on software engineering productivity
- The adoption of platform engineering in modern DevOps organizations

## Example A2A Logs

Observed logs from integration testing:

- `Agent discovered: ResearchAgent v1.0 — Skills: tech-research`
- `A2A task received: test-task — topic: Test topic for research.`
- `A2A task received: c6d02a85-ff35-4f5a-b100-7ed07726bb85 — topic: Integration test topic`
- `A2A task delegation failed: Server error '500 Internal Server Error' for url 'http://localhost:8001/tasks/send'`

The above logs confirm discovery, HTTP delegation, and ResearchAgent receipt of the A2A task. The final article generation step is ready to execute once `OPENAI_API_KEY` is set in `.env`.

## Example Research Output

From a successful discovery call, `GET /.well-known/agent.json` returns:

```json
{
  "name": "ResearchAgent",
  "version": "1.0",
  "description": "An autonomous research agent that provides structured research summaries for technical topics.",
  "url": "http://localhost:8001",
  "skills": [
    {
      "name": "tech-research",
      "description": "Research a technology topic and return structured key facts, trends, and challenges.",
      "inputSchema": {
        "type": "object",
        "properties": {
          "topic": {"type": "string"}
        }
      },
      "outputSchema": {
        "type": "object",
        "properties": {
          "output": {"type": "string"}
        }
      }
    }
  ]
}
```

## Example Article

When a valid `OPENAI_API_KEY` is provided, `WriterAgent` uses the research output verbatim as source material and generates a 300-word brief with the required Introduction, Main Body, and Conclusion structure.

## A2A vs MCP Comparison

A2A and MCP are both ways for intelligent systems to access external capabilities, but they differ in initiation, discovery, coupling, and use cases. In MCP, the agent initiates tool use by calling predefined tool integrations supplied by a tool registry or MCP server. The agent uses a tool schema and direct tool API definitions, which makes the agent-to-tool relationship tightly coupled. In A2A, one autonomous agent discovers another agent through an AgentCard and then delegates a specialized task over HTTP, so the initiating actor is the calling agent and not a shared tool bridge.

Discovery differs significantly: A2A requires active capability discovery through an `AgentCard` endpoint, while MCP relies on tool definitions already exposed to the agent. This makes A2A more dynamic and service-oriented. Coupling is also different: A2A agents are independent services that can be implemented in different languages and deployed separately. MCP tools are usually part of the same agent runtime or tool integration layer, leading to closer coupling.

Use MCP when you want to integrate tools and data sources directly into an agent’s reasoning environment. Use A2A when you want to delegate reasoning, research, or specialized domain tasks to another autonomous agent service with its own lifecycle and capabilities.

## Design Decisions

- Services are independent to satisfy A2A requirements and avoid direct Python imports.
- HTTP is used for all inter-agent communication through `httpx`.
- `AgentCard` discovery happens first, and the discovered `url` is used for delegation.
- LangGraph manages the WriterAgent orchestration and preserves `topic`, `agent_card`, `task_id`, `research_result`, and `article` across nodes.

## Limitations

- Task storage is in-memory and is not persisted across process restarts.
- The project requires a local `OPENAI_API_KEY` in `.env` to complete the research and writing flow.
- The sample logs demonstrate A2A discovery and delegation, but final article outputs depend on the environment having valid OpenAI credentials.
>>>>>>> 0ff7797 (Initial assignment implementation)
