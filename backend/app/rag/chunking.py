"""Text chunking with overlap for RAG.

We split on paragraph boundaries when possible, then apply a sliding window.
This reduces mid-sentence cuts compared to naive fixed-size splits.
Trade-off: slightly irregular chunk sizes vs. better semantic coherence.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class TextChunk:
    text: str
    index: int


def chunk_text(text: str, chunk_size: int, chunk_overlap: int) -> list[TextChunk]:
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")
    normalized = text.replace("\r\n", "\n").strip()
    if not normalized:
        return []

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", normalized) if p.strip()]
    pieces: list[str] = []
    for p in paragraphs:
        if len(p) <= chunk_size:
            pieces.append(p)
        else:
            pieces.extend(_window_split(p, chunk_size, chunk_overlap))

    chunks: list[TextChunk] = []
    buf = ""
    for piece in pieces:
        if not buf:
            buf = piece
            continue
        if len(buf) + 1 + len(piece) <= chunk_size:
            buf = f"{buf}\n\n{piece}"
        else:
            chunks.extend(_emit_windows(buf, chunk_size, chunk_overlap))
            buf = piece
    if buf:
        chunks.extend(_emit_windows(buf, chunk_size, chunk_overlap))

    return [TextChunk(text=c, index=i) for i, c in enumerate(chunks)]


def _window_split(text: str, chunk_size: int, overlap: int) -> list[str]:
    return [w for w, _ in _windows(text, chunk_size, overlap)]


def _emit_windows(text: str, chunk_size: int, overlap: int) -> list[str]:
    return [w for w, _ in _windows(text, chunk_size, overlap)]


def _windows(text: str, chunk_size: int, overlap: int) -> list[tuple[str, int]]:
    if len(text) <= chunk_size:
        return [(text, 0)]
    step = max(chunk_size - overlap, 1)
    out: list[tuple[str, int]] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        out.append((text[start:end], start))
        if end == len(text):
            break
        start += step
    return out
