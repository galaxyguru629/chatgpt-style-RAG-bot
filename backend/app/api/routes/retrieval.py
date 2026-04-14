from fastapi import APIRouter, Query

from app.rag.retriever import retrieve
from app.schemas.chat import SourceChunk

router = APIRouter(prefix="/retrieve", tags=["retrieval"])


@router.get("", response_model=list[SourceChunk])
async def retrieve_endpoint(q: str = Query(..., min_length=1), top_k: int | None = Query(default=None, ge=1, le=50)):
    chunks = retrieve(q, top_k=top_k)
    out: list[SourceChunk] = []
    for c in chunks:
        out.append(
            SourceChunk(
                id=c.id,
                text=c.text,
                score=c.distance,
                metadata={k: str(v) for k, v in (c.metadata or {}).items()},
            )
        )
    return out
