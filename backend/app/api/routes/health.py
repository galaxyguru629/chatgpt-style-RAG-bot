from fastapi import APIRouter

from app.config import settings
from app.llm.client import get_llm_client
from app.rag.vector_store import get_vector_store
from app.schemas.common import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    llm = get_llm_client()
    llm_ok = await llm.health()
    try:
        n = get_vector_store().count()
    except Exception:
        n = 0
    return HealthResponse(
        status="ok",
        llm_provider=settings.llm_provider,
        llm_model=llm.model,
        llm_reachable=llm_ok,
        ollama_reachable=llm_ok,
        chroma_documents=n,
    )
