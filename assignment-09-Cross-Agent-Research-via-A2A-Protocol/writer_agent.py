from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from config import WRITER_AGENT_PORT
from graphs.writer_graph import create_writer_graph
from nodes.writer_nodes import WriterState
from utils.logging_config import configure_logging

configure_logging()
logger = logging.getLogger("writer_agent")
app = FastAPI(title="WriterAgent", version="1.0")

GRAPH = create_writer_graph()


class WriteRequest(BaseModel):
    topic: str


class WriteResponse(BaseModel):
    topic: str
    task_id: str
    research_result: str
    article: str


@app.post("/research", response_model=WriteResponse)
def run_research_flow(request: WriteRequest) -> WriteResponse:
    if not request.topic.strip():
        raise HTTPException(status_code=400, detail="Topic must not be empty.")

    state: WriterState = {
        "topic": request.topic.strip(),
    }
    try:
        result = GRAPH.invoke(state)
    except Exception as exc:
        logger.error("WriterAgent workflow failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))

    article = result.get("article")
    research_result = result.get("research_result")
    task_id = result.get("task_id")
    if not article or not research_result or not task_id:
        raise HTTPException(
            status_code=500,
            detail="WriterAgent workflow completed without generating the expected output.",
        )

    return WriteResponse(
        topic=request.topic,
        task_id=task_id,
        research_result=research_result,
        article=article,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=WRITER_AGENT_PORT)
