from pydantic import BaseModel, Field


class SourceChunk(BaseModel):
    id: str
    text: str
    score: float | None = None
    metadata: dict[str, str] = Field(default_factory=dict)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: str | None = Field(default=None, description="Stable id for server-side memory")
    stream: bool = True
    use_agent: bool = Field(
        default=False,
        description="Enable multi-step tool use (slower; better for complex queries)",
    )
    top_k: int | None = Field(default=None, ge=1, le=50)


class ChatResponse(BaseModel):
    reply: str
    sources: list[SourceChunk] = Field(default_factory=list)
    session_id: str | None = None
