from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    llm_provider: str = "unknown"
    llm_model: str = ""
    llm_reachable: bool = False
    # Backward compatibility for older frontend payload handling.
    ollama_reachable: bool = False
    chroma_documents: int = 0
