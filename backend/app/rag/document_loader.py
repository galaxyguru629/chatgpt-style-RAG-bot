"""Load text from uploads: plain text, PDF, DOCX."""

from __future__ import annotations

import io
import logging
from pathlib import Path

_log = logging.getLogger(__name__)


def load_bytes(filename: str, data: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext in {".txt", ".md", ".markdown"}:
        return data.decode("utf-8", errors="replace")
    if ext == ".pdf":
        return _load_pdf(data)
    if ext in {".docx"}:
        return _load_docx(data)
    raise ValueError(f"Unsupported file type: {ext}")


def _load_pdf(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    parts: list[str] = []
    for page in reader.pages:
        t = page.extract_text() or ""
        if t.strip():
            parts.append(t)
    return "\n\n".join(parts).strip()


def _load_docx(data: bytes) -> str:
    import docx

    doc = docx.Document(io.BytesIO(data))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip()).strip()
