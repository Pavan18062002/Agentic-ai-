
from typing import Any, Dict, List, Optional, TypedDict
from langchain_core.documents import Document


class GraphState(TypedDict, total=False):
    question: str
    retrieved_docs: List[Document]
    relevant_docs: List[Document]
    generation: Optional[str]
    is_relevant: Optional[bool]
    grading_trace: List[Dict[str, Any]]
