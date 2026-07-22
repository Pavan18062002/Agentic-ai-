from typing import TypedDict, List, Dict, Any


class SessionEntry(TypedDict):
    turn: int
    query: str
    worker: str
    summary: str


class AssistantState(TypedDict):
    messages: List[str]
    route: str
    worker_result: str
    session_history: List[SessionEntry]
    thread_id: str
