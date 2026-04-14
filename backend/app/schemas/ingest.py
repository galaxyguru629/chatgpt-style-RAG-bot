from pydantic import BaseModel, Field


class IngestTextRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Raw text to index")
    source_id: str | None = Field(default=None, description="Logical document id for citations")
    metadata: dict[str, str] | None = None


class IngestResponse(BaseModel):
    chunks_indexed: int
    source_id: str | None
