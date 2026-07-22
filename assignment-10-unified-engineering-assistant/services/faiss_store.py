from __future__ import annotations

import pickle
from pathlib import Path
from typing import Any, List

import faiss
import numpy as np


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


class Document(dict):
    def __init__(self, page_content: str, metadata: dict[str, Any]) -> None:
        super().__init__(page_content=page_content, metadata=metadata)
        self.page_content = page_content
        self.metadata = metadata


class FAISS:
    def __init__(self, index: faiss.IndexFlatIP, documents: list[Document], embeddings: Any) -> None:
        self.index = index
        self.documents = documents
        self.embeddings = embeddings

    @staticmethod
    def from_documents(documents: list[Document], embeddings: Any) -> "FAISS":
        vectors = np.vstack([embeddings.embed_documents([doc.page_content])[0] for doc in documents]).astype("float32")
        faiss.normalize_L2(vectors)
        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)
        return FAISS(index=index, documents=documents, embeddings=embeddings)

    def save_local(self, path: str) -> None:
        path_obj = Path(path)
        ensure_dir(path_obj)
        index_file = path_obj / "index.faiss"
        docs_file = path_obj / "documents.pkl"
        faiss.write_index(self.index, str(index_file))
        with open(docs_file, "wb") as fh:
            pickle.dump(self.documents, fh)

    @staticmethod
    def load_local(path: str, embeddings: Any) -> "FAISS":
        path_obj = Path(path)
        index_file = path_obj / "index.faiss"
        docs_file = path_obj / "documents.pkl"
        legacy_docs_file = path_obj / "index.pkl"
        if not index_file.exists() or (not docs_file.exists() and not legacy_docs_file.exists()):
            raise FileNotFoundError("FAISS index files not found. Run scripts/rebuild_faiss.py")
        index = faiss.read_index(str(index_file))
        docs_path = docs_file if docs_file.exists() else legacy_docs_file
        with open(docs_path, "rb") as fh:
            documents = pickle.load(fh)
        return FAISS(index=index, documents=documents, embeddings=embeddings)

    def similarity_search(self, query: str, k: int = 3) -> list[Document]:
        query_vec = np.array(self.embeddings(query), dtype="float32").reshape(1, -1)
        faiss.normalize_L2(query_vec)
        if self.index.ntotal == 0:
            return []
        distances, indices = self.index.search(query_vec, k)
        results: list[Document] = []
        for idx in indices[0]:
            if idx < 0 or idx >= len(self.documents):
                continue
            results.append(self.documents[idx])
        return results
