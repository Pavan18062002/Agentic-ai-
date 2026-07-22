from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class NoteCreate(BaseModel):
    """Input model for creating a note. Both fields are required and non-empty."""

    title: str = Field(..., min_length=1, description="Title of the note")
    body: str = Field(..., min_length=1, description="Body / content of the note")


class Note(BaseModel):
    """Output model representing a stored note."""

    id: int
    title: str
    body: str
    created_at: datetime

    model_config = {"from_attributes": True}


class NoteListResponse(BaseModel):
    """Paginated list response for GET /notes."""

    items: list[Note]
    total: int
    limit: int
    offset: int
