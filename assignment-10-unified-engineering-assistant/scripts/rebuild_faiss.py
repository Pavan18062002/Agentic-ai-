from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.faiss_store import Document, FAISS


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


class SimpleEmbeddings:
    def __init__(self, dim: int = 128) -> None:
        self.dim = dim

    def _embed_text(self, text: str) -> list[float]:
        vector = [0.0] * self.dim
        for token in tokenize(text):
            vector[abs(hash(token)) % self.dim] += 1.0
        magnitude = sum(x * x for x in vector) ** 0.5
        if magnitude > 0:
            return [x / magnitude for x in vector]
        return vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_text(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed_text(text)


def rebuild_index() -> None:
    docs: List[Document] = [
        Document(
            page_content=(
                "A monolith uses a single deployable application binary or process; "
                "microservices split architecture into many small services that can be "
                "developed, deployed, and scaled independently."
            ),
            metadata={"title": "Microservices vs Monolith"},
        ),
        Document(
            page_content=(
                "Trunk-based development encourages developers to commit to a shared main "
                "branch frequently. This reduces merge conflicts and improves release flow."
            ),
            metadata={"title": "Trunk-based Development"},
        ),
        Document(
            page_content=(
                "DevOps best practices include infrastructure as code, continuous integration, "
                "observability, and small incremental deployments. These practices help teams "
                "respond to incidents faster and keep blocked work moving."
            ),
            metadata={"title": "DevOps Best Practices"},
        ),
        Document(
            page_content=(
                "Architecture patterns such as event-driven services, layered architecture, "
                "and service mesh design help engineering teams build scalable and maintainable systems."
            ),
            metadata={"title": "Architecture Patterns"},
        ),
    ]

    embeddings = SimpleEmbeddings()
    index_path = Path("faiss_index")
    index_path.mkdir(exist_ok=True)
    index = FAISS.from_documents(docs, embeddings)
    index.save_local(str(index_path))
    print("Built FAISS index in ./faiss_index")


if __name__ == "__main__":
    rebuild_index()
