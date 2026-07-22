from __future__ import annotations

import logging
import uuid

import httpx
from openai import OpenAI, OpenAIError

from config import OPENAI_API_KEY, OPENAI_MODEL, RESEARCH_AGENT_URL
from typing_extensions import TypedDict

logger = logging.getLogger("writer_agent")


class WriterState(TypedDict, total=False):
    topic: str
    agent_card: dict[str, object]
    task_id: str
    research_result: str
    article: str


def get_openai_client() -> OpenAI:
    if not OPENAI_API_KEY:
        raise RuntimeError(
            "OPENAI_API_KEY is missing. Set it in .env or environment variables."
        )
    return OpenAI(api_key=OPENAI_API_KEY)


def discovery_node(state: WriterState) -> WriterState:
    topic = state.get("topic")
    if not topic:
        raise ValueError("Missing topic in state for discovery node.")

    try:
        response = httpx.get(
            f"{RESEARCH_AGENT_URL}/.well-known/agent.json",
            timeout=10.0,
        )
        response.raise_for_status()
        agent_card = response.json()
    except httpx.HTTPError as exc:
        logger.error("ResearchAgent discovery failed: %s", exc)
        raise RuntimeError("Unable to discover ResearchAgent over HTTP.")

    name = agent_card.get("name")
    version = agent_card.get("version")
    skills = agent_card.get("skills", [])
    if not isinstance(skills, list):
        raise RuntimeError("Invalid AgentCard skills format.")
    skill_names = [skill.get("name") for skill in skills if isinstance(skill, dict)]

    if not name or not version:
        raise RuntimeError("Discovered AgentCard is missing required metadata.")
    if not skill_names:
        raise RuntimeError("Discovered AgentCard does not expose any skills.")

    if not any(skill_name == "tech-research" for skill_name in skill_names):
        raise RuntimeError("Discovered ResearchAgent does not expose a tech-research skill.")

    logger.info("Agent discovered: %s v%s — Skills: %s", name, version, ", ".join(skill_names))
    state["agent_card"] = agent_card
    return state


def delegation_node(state: WriterState) -> WriterState:
    agent_card = state.get("agent_card")
    topic = state.get("topic")
    if not isinstance(agent_card, dict):
        raise ValueError("Missing agent_card in state for delegation node.")
    if not topic:
        raise ValueError("Missing topic in state for delegation node.")

    task_id = str(uuid.uuid4())
    payload = {
        "id": task_id,
        "message": {
            "role": "user",
            "content": topic,
        },
    }

    agent_url = agent_card.get("url")
    if not agent_url:
        raise RuntimeError("Discovered AgentCard lacks a URL for delegation.")

    task_endpoint = f"{agent_url.rstrip('/')}/tasks/send"
    try:
        response = httpx.post(task_endpoint, json=payload, timeout=20.0)
        response.raise_for_status()
        task_result = response.json()
    except httpx.HTTPError as exc:
        logger.error("A2A task delegation failed: %s", exc)
        raise RuntimeError("Unable to delegate task to ResearchAgent over HTTP.")

    returned_id = task_result.get("id")
    status = task_result.get("status")
    research_output = task_result.get("output")
    if returned_id != task_id:
        raise RuntimeError("ResearchAgent returned a mismatched task ID.")
    if status != "completed":
        raise RuntimeError("ResearchAgent task did not complete successfully.")
    if not isinstance(research_output, str) or not research_output.strip():
        raise RuntimeError("ResearchAgent returned empty research output.")

    state["task_id"] = task_id
    state["research_result"] = research_output.strip()
    logger.info(
        "A2A task %s completed. Research received (%d characters).",
        task_id,
        len(research_output.strip()),
    )
    return state


def writer_node(state: WriterState) -> WriterState:
    research_result = state.get("research_result")
    if not research_result:
        raise ValueError("Missing research_result in state for writer node.")

    try:
        client = get_openai_client()
        prompt = (
            "You are a writer creating a concise research brief using delegated factual research output as source material. "
            "Use the research exactly as source material and avoid generic language unrelated to the findings.\n\n"
            "Research Source:\n"
            f"{research_result}\n\n"
            "Create a brief with these sections:\n"
            "1. Introduction (60-80 words)\n"
            "2. Main Body with two paragraphs. Each paragraph should reference at least one concrete fact from the research output.\n"
            "3. Conclusion (60-80 words)\n\n"
            "The full article should be around 300 words. Clearly cite or paraphrase the research facts in each paragraph.\n"
        )
        response = client.responses.create(
            model=OPENAI_MODEL,
            input=prompt,
            max_output_tokens=900,
            temperature=0.3,
            top_p=1.0,
        )
        article = response.output[0].content[0].text.strip()
        if not article:
            raise RuntimeError("OpenAI returned an empty article.")
        state["article"] = article
        return state
    except OpenAIError as exc:
        logger.error("OpenAI writing call failed: %s", exc)
        raise RuntimeError("OpenAI failed to generate the research brief.")
