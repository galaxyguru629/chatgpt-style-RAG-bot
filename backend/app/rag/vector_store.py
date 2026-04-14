"""ChromaDB vector store with persistent on-disk index.

Chroma trades maximum raw speed vs. FAISS for simpler ops (CRUD, metadata filters).
For larger scale, consider Qdrant/Milvus + separate embedding workers.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings

_log = logging.getLogger(__name__)


@dataclass
class RetrievedChunk:
    id: str
    text: str
    distance: float | None
    metadata: dict[str, Any]


class VectorStore:
    def __init__(self) -> None:
        settings.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(
            path=str(settings.chroma_persist_dir),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=settings.chroma_collection,
            metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        return self._collection.count()

    def add_chunks(
        self,
        texts: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]],
        ids: list[str] | None = None,
    ) -> list[str]:
        if not texts:
            return []
        if ids is None:
            ids = [str(uuid.uuid4()) for _ in texts]
        self._collection.add(ids=ids, documents=texts, embeddings=embeddings, metadatas=metadatas)
        return ids

    def query(self, embedding: list[float], k: int) -> list[RetrievedChunk]:
        res = self._collection.query(
            query_embeddings=[embedding],
            n_results=k,
            include=["documents", "metadatas", "distances"],
        )
        ids = (res.get("ids") or [[]])[0]
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]
        out: list[RetrievedChunk] = []
        for i, cid in enumerate(ids):
            meta = dict(metas[i] or {})
            dist = float(dists[i]) if dists and i < len(dists) and dists[i] is not None else None
            out.append(RetrievedChunk(id=cid, text=docs[i] or "", distance=dist, metadata=meta))
        return out


_store: VectorStore | None = None


def get_vector_store() -> VectorStore:
    global _store
    if _store is None:
        _store = VectorStore()
    return _store
