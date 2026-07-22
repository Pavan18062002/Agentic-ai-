from __future__ import annotations

from typing import Any, Dict, List


class SupervisorState:
    def __init__(self, question: str):
        self.question = question
        self.documents: List[Dict[str, Any]] = []
        self.trace: List[Dict[str, Any]] = []
        self.answer: str | None = None
        self.completed = False


def run_supervisor(question: str, server, max_iterations: int = 5) -> Dict[str, Any]:
    """Coordinate a simple supervisor -> worker -> supervisor loop."""
    state = SupervisorState(question)

    for step in range(max_iterations):
        if step == 0:
            response = server.handle_request({"tool": "retrieval_worker", "args": {"question": question}})
            state.trace.append({"step": step, "worker": "retrieval_worker", "action": "retrieve"})
            state.documents = response.get("documents", [])
        elif step == 1:
            response = server.handle_request({"tool": "relevance_worker", "args": {"question": question, "documents": state.documents}})
            state.trace.append({"step": step, "worker": "relevance_worker", "action": "relevance_check"})
            state.documents = response.get("documents", [])
        elif step == 2:
            response = server.handle_request({"tool": "generation_worker", "args": {"question": question, "documents": state.documents}})
            state.trace.append({"step": step, "worker": "generation_worker", "action": "generate"})
            state.answer = response.get("answer", "")
        else:
            response = server.handle_request({"tool": "finalize_worker", "args": {"answer": state.answer or ""}})
            state.trace.append({"step": step, "worker": "finalize_worker", "action": "finalize"})
            state.answer = response.get("answer", state.answer)
            state.completed = response.get("completed", False)
            break

    return {
        "question": question,
        "answer": state.answer or "",
        "completed": state.completed,
        "trace": state.trace,
    }
