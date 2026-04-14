"""Top-k retrieval with optional distance filtering."""

from __future__ import annotations

import logging

from app.config import settings
from app.rag.embeddings import embed_query
from app.rag.vector_store import RetrievedChunk, get_vector_store

_log = logging.getLogger(__name__)


def retrieve(query: str, top_k: int | None = None) -> list[RetrievedChunk]:
    k = top_k or settings.retrieval_top_k
    store = get_vector_store()
    qemb = embed_query(query)
    chunks = store.query(qemb, k=k)
    if settings.retrieval_min_score is not None:
        # Chroma cosine distance: lower is more similar
        chunks = [c for c in chunks if c.distance is not None and c.distance <= settings.retrieval_min_score]
    _log.debug("Retrieved %d chunks for query len=%d", len(chunks), len(query))
    return chunks
