from typing import Literal

from pydantic import BaseModel, field_validator


class TextRequest(BaseModel):
    text: str

    @field_validator("text")
    @classmethod
    def text_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("text must not be empty")
        return v


class SummariseResponse(BaseModel):
    summary: str
    word_count: int


class ClassifyResponse(BaseModel):
    category: Literal["bug", "feature", "question", "feedback"]
    confidence: float
    rationale: str
