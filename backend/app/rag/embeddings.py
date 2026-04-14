"""Local embedding model via sentence-transformers (free, runs on CPU/GPU)."""

from __future__ import annotations

import logging
from threading import Lock
from typing import Any

from app.config import settings

_log = logging.getLogger(__name__)
_lock = Lock()
_model: Any = None


def get_embedding_model():
    global _model
    with _lock:
        if _model is None:
            from sentence_transformers import SentenceTransformer

            _log.info("Loading embedding model %s on %s", settings.embedding_model_name, settings.embedding_device)
            _model = SentenceTransformer(settings.embedding_model_name, device=settings.embedding_device)
        return _model


def embed_texts(texts: list[str]) -> list[list[float]]:
    model = get_embedding_model()
    vectors = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return vectors.tolist()


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]
