from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class Skill(BaseModel):
    name: str
    description: str
    inputSchema: dict[str, Any]
    outputSchema: dict[str, Any]


class AgentCard(BaseModel):
    name: str
    version: str
    description: str
    url: str
    skills: list[Skill]


class TaskMessage(BaseModel):
    role: str = Field(..., example="user")
    content: str = Field(..., example="research topic")


class TaskRequest(BaseModel):
    id: str = Field(..., description="Unique task identifier")
    message: TaskMessage


class TaskResult(BaseModel):
    id: str
    status: str = Field("completed", description="Task status")
    output: str
