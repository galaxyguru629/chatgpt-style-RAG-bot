from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "RAG Agent API"
    debug: bool = False

    # LLM provider
    llm_provider: Literal["groq", "together", "ollama"] = "groq"
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_api_key: str = ""
    llm_model: str = "llama-3.1-8b-instant"

    # Ollama (fallback/self-hosted)
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2"
    ollama_embed_model: str | None = None  # unused when using sentence-transformers
    request_timeout_s: float = 120.0
    max_retries: int = 3

    # Embeddings (sentence-transformers — local, no API cost)
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_device: str = "cpu"

    # Chroma persistence
    chroma_persist_dir: Path = Path(__file__).resolve().parent.parent / "data" / "chroma"
    chroma_collection: str = "documents"

    # Chunking
    chunk_size: int = 512
    chunk_overlap: int = 80

    # Retrieval
    retrieval_top_k: int = 5
    retrieval_min_score: float | None = None  # if set, filter by distance (lower is better for L2)

    # Agent
    agent_max_steps: int = 6
    agent_enable_http_tool: bool = False

    # Conversation memory
    max_history_messages: int = 20
    max_context_chars: int = 12000  # soft budget for history + RAG injection


settings = Settings()
