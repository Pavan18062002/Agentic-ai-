from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, HTTPException
from openai import OpenAI, OpenAIError

from config import OPENAI_API_KEY, OPENAI_MODEL, OPENAI_TIMEOUT, RESEARCH_AGENT_URL
from models.a2a_models import AgentCard, Skill, TaskMessage, TaskRequest, TaskResult
from utils.logging_config import configure_logging

configure_logging()
logger = logging.getLogger("research_agent")
app = FastAPI(title="ResearchAgent", version="1.0")

TASK_STORE: dict[str, TaskResult] = {}

RESEARCH_SKILL_NAME = "tech-research"

SKILL_INPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "topic": {"type": "string"}
    },
}
SKILL_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "output": {"type": "string"}
    },
}


def get_openai_client() -> OpenAI:
    if not OPENAI_API_KEY:
        raise RuntimeError(
            "OPENAI_API_KEY is missing. Set it in .env or environment variables."
        )
    return OpenAI(api_key=OPENAI_API_KEY)


def build_agent_card() -> AgentCard:
    return AgentCard(
        name="ResearchAgent",
        version="1.0",
        description="An autonomous research agent that provides structured research summaries for technical topics.",
        url=RESEARCH_AGENT_URL,
        skills=[
            Skill(
                name=RESEARCH_SKILL_NAME,
                description="Research a technology topic and return structured key facts, trends, and challenges.",
                inputSchema=SKILL_INPUT_SCHEMA,
                outputSchema=SKILL_OUTPUT_SCHEMA,
            )
        ],
    )


@app.get("/.well-known/agent.json", response_model=AgentCard)
def discover_agent() -> AgentCard:
    return build_agent_card()


@app.post("/tasks/send", response_model=TaskResult)
def send_task(task_request: TaskRequest) -> TaskResult:
    content = task_request.message.content.strip()
    logger.info(
        "A2A task received: %s — topic: %s",
        task_request.id,
        content,
    )

    try:
        research_output = perform_research(content)
    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error))

    task_result = TaskResult(
        id=task_request.id,
        status="completed",
        output=research_output,
    )
    TASK_STORE[task_request.id] = task_result
    return task_result


@app.get("/tasks/{task_id}", response_model=TaskResult)
def get_task(task_id: str) -> TaskResult:
    if task_id not in TASK_STORE:
        raise HTTPException(status_code=404, detail="Task not found")
    return TASK_STORE[task_id]


def perform_research(topic: str) -> str:
    try:
        client = get_openai_client()
        prompt = (
            "You are a research assistant. Provide structured research for the following topic. "
            "Return exactly the sections below and do not add extra headings.\n\n"
            f"Topic: {topic}\n\n"
            "3 Key Facts:\n"
            "1. \n"
            "2. \n"
            "3. \n\n"
            "2 Current Trends:\n"
            "1. \n"
            "2. \n\n"
            "1 Notable Challenge:\n"
            ""
        )
        response = client.responses.create(
            model=OPENAI_MODEL,
            input=prompt,
            max_output_tokens=700,
            temperature=0.2,
            top_p=1.0,
        )
        output = response.output[0].content[0].text.strip()
        if not output:
            raise RuntimeError("OpenAI returned an empty research response.")
        if "3 Key Facts" not in output or "2 Current Trends" not in output or "1 Notable Challenge" not in output:
            raise RuntimeError("OpenAI response did not include the required structured sections.")
        return output
    except OpenAIError as exc:
        logger.error("OpenAI research call failed: %s", exc)
        raise RuntimeError("OpenAI research call failed. See server logs for details.")

if __name__ == "__main__":
        import uvicorn
        uvicorn.run(
            "research_agent:app",
            host="0.0.0.0",
            port=8001,
            reload=False,
        )