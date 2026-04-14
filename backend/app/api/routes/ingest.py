import logging
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.rag.document_loader import load_bytes
from app.rag.pipeline import index_text
from app.schemas.ingest import IngestResponse, IngestTextRequest

router = APIRouter(prefix="/ingest", tags=["ingest"])
_log = logging.getLogger(__name__)


@router.post("/text", response_model=IngestResponse)
async def ingest_text(body: IngestTextRequest) -> IngestResponse:
    meta = body.metadata or {}
    n = index_text(body.text, body.source_id, meta)
    return IngestResponse(chunks_indexed=n, source_id=body.source_id)


@router.post("/file", response_model=IngestResponse)
async def ingest_file(
    file: Annotated[UploadFile, File(...)],
    source_id: Annotated[str | None, Form()] = None,
) -> IngestResponse:
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty file")
    try:
        text = load_bytes(file.filename or "upload.txt", data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    if not text.strip():
        raise HTTPException(status_code=400, detail="No extractable text")
    sid = source_id or (file.filename or "upload")
    n = index_text(text, sid, {"filename": file.filename or ""})
    return IngestResponse(chunks_indexed=n, source_id=sid)
