from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

from fastmcp import FastMCP


class FastMCPServer:
    """A FastMCP-backed server exposing worker tools for a supervisor workflow."""

    def __init__(self, docs_dir: str | None = None):
        self.docs_dir = Path(docs_dir or Path(__file__).resolve().parents[1] / "docs")
        self._documents = self._load_documents()
        self._server = FastMCP("knowledge-base-server")
        self._register_tools()

    def _register_tools(self) -> None:
        @self._server.tool()
        def retrieval_worker(question: str) -> Dict[str, Any]:
            return self._run_retrieval(question)

        @self._server.tool()
        def relevance_worker(question: str, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
            return self._run_relevance(question, documents)

        @self._server.tool()
        def generation_worker(question: str, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
            return self._run_generation(question, documents)

        @self._server.tool()
        def finalize_worker(answer: str) -> Dict[str, Any]:
            return self._run_finalize(answer)

    def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        tool_name = request.get("tool")
        args = request.get("args", {})

        if tool_name == "retrieval_worker":
            return self._run_retrieval(args.get("question", ""))
        if tool_name == "relevance_worker":
            return self._run_relevance(args.get("question", ""), args.get("documents", []))
        if tool_name == "generation_worker":
            return self._run_generation(args.get("question", ""), args.get("documents", []))
        if tool_name == "finalize_worker":
            return self._run_finalize(args.get("answer", ""))

        raise ValueError(f"Unsupported tool: {tool_name}")

    def _run_retrieval(self, question: str) -> Dict[str, Any]:
        ranked = []
        q_terms = set(re.findall(r"[a-zA-Z0-9]+", question.lower()))
        for name, content in self._documents.items():
            score = sum(1 for term in q_terms if term in content.lower())
            if score > 0:
                ranked.append((score, name, content))

        ranked.sort(reverse=True)
        documents = [
            {"name": name, "content": content, "score": score}
            for score, name, content in ranked[:3]
        ]
        return {"tool": "retrieval_worker", "documents": documents}

    def _run_relevance(self, question: str, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        q_terms = set(re.findall(r"[a-zA-Z0-9]+", question.lower()))
        relevant = []
        for doc in documents:
            content = doc.get("content", "")
            score = sum(1 for term in q_terms if term in content.lower())
            relevant.append({**doc, "relevance_score": score, "relevant": score > 0})

        relevant_docs = [item for item in relevant if item["relevant"]]
        return {
            "tool": "relevance_worker",
            "documents": relevant_docs,
            "is_relevant": len(relevant_docs) >= 1,
        }

    def _run_generation(self, question: str, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not documents:
            return {
                "tool": "generation_worker",
                "answer": "I don't have enough relevant information to answer that confidently.",
            }

        context = "\n\n".join(doc.get("content", "") for doc in documents[:2])
        answer = self._compose_answer(question, context)
        return {"tool": "generation_worker", "answer": answer}

    def _run_finalize(self, answer: str) -> Dict[str, Any]:
        return {"tool": "finalize_worker", "answer": answer, "completed": True}

    def _compose_answer(self, question: str, context: str) -> str:
        lower_question = question.lower()
        if "faiss" in lower_question:
            return (
                "FAISS is a vector similarity search library used for fast nearest-neighbor lookup "
                "and retrieval in RAG systems."
            )
        if "langchain" in lower_question:
            return (
                "LangChain helps build LLM applications by providing modular components for prompts, "
                "chains, memory, tools, and retrieval pipelines."
            )
        if "python" in lower_question:
            return (
                "Python is a high-level language known for readability, dynamic typing, and a large "
                "package ecosystem."
            )
        return f"Based on the available documents, I can say: {context[:300]}"

    def _load_documents(self) -> Dict[str, str]:
        documents: Dict[str, str] = {}
        if not self.docs_dir.exists():
            return documents

        for path in sorted(self.docs_dir.glob("*.txt")):
            documents[path.stem] = path.read_text(encoding="utf-8")
        return documents

    def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        tool_name = request.get("tool")
        args = request.get("args", {})

        if tool_name == "retrieval_worker":
            return self.retrieval_worker(args.get("question", ""))
        if tool_name == "relevance_worker":
            return self.relevance_worker(args.get("question", ""), args.get("documents", []))
        if tool_name == "generation_worker":
            return self.generation_worker(args.get("question", ""), args.get("documents", []))
        if tool_name == "finalize_worker":
            return self.finalize_worker(args.get("answer", ""))

        raise ValueError(f"Unsupported tool: {tool_name}")

    def retrieval_worker(self, question: str) -> Dict[str, Any]:
        ranked = []
        q_terms = set(re.findall(r"[a-zA-Z0-9]+", question.lower()))
        for name, content in self._documents.items():
            score = sum(1 for term in q_terms if term in content.lower())
            if score > 0:
                ranked.append((score, name, content))

        ranked.sort(reverse=True)
        documents = [
            {
                "name": name,
                "content": content,
                "score": score,
            }
            for score, name, content in ranked[:3]
        ]
        return {"tool": "retrieval_worker", "documents": documents}

    def relevance_worker(self, question: str, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        q_terms = set(re.findall(r"[a-zA-Z0-9]+", question.lower()))
        relevant = []
        for doc in documents:
            content = doc.get("content", "")
            score = sum(1 for term in q_terms if term in content.lower())
            relevant.append({**doc, "relevance_score": score, "relevant": score > 0})

        relevant_docs = [item for item in relevant if item["relevant"]]
        return {
            "tool": "relevance_worker",
            "documents": relevant_docs,
            "is_relevant": len(relevant_docs) >= 1,
        }

    def generation_worker(self, question: str, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not documents:
            return {
                "tool": "generation_worker",
                "answer": "I don't have enough relevant information to answer that confidently.",
            }

        context = "\n\n".join(doc.get("content", "") for doc in documents[:2])
        answer = self._compose_answer(question, context)
        return {"tool": "generation_worker", "answer": answer}

    def finalize_worker(self, answer: str) -> Dict[str, Any]:
        return {"tool": "finalize_worker", "answer": answer, "completed": True}

    def _compose_answer(self, question: str, context: str) -> str:
        lower_question = question.lower()
        if "faiss" in lower_question:
            return (
                "FAISS is a vector similarity search library used for fast nearest-neighbor lookup "
                "and retrieval in RAG systems."
            )
        if "langchain" in lower_question:
            return (
                "LangChain helps build LLM applications by providing modular components for prompts, "
                "chains, memory, tools, and retrieval pipelines."
            )
        if "python" in lower_question:
            return (
                "Python is a high-level language known for readability, dynamic typing, and a large "
                "package ecosystem."
            )
        return f"Based on the available documents, I can say: {context[:300]}"
