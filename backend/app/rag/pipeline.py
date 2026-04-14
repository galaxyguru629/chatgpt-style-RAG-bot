"""Orchestrates chunking, embedding, and indexing."""

from __future__ import annotations

import logging
from typing import Any

from app.config import settings
from app.rag.chunking import chunk_text
from app.rag.embeddings import embed_texts
from app.rag.vector_store import get_vector_store

_log = logging.getLogger(__name__)


def index_text(text: str, source_id: str | None, extra_metadata: dict[str, str] | None) -> int:
    chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        return 0
    texts = [c.text for c in chunks]
    embeddings = embed_texts(texts)
    metadatas: list[dict[str, Any]] = []
    sid = source_id or "inline"
    for c in chunks:
        meta: dict[str, Any] = {"source_id": sid, "chunk_index": str(c.index)}
        if extra_metadata:
            meta.update({k: str(v) for k, v in extra_metadata.items()})
        metadatas.append(meta)
    get_vector_store().add_chunks(texts=texts, embeddings=embeddings, metadatas=metadatas)
    _log.info("Indexed %d chunks for source_id=%s", len(texts), sid)
    return len(texts)
