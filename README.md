# RAG Agent (monorepo)

Production-style stack with free-tier friendly LLM providers:

- **LLM**: [Groq](https://groq.com/) (default), [Together AI](https://www.together.ai/), or [Ollama](https://ollama.com/)
- **Embeddings**: [sentence-transformers](https://www.sbert.net/) (`all-MiniLM-L6-v2`)
- **Vector DB**: [Chroma](https://www.trychroma.com/) (persistent)
- **API**: FastAPI + httpx + tenacity
- **UI**: React + Vite + TypeScript (SSE streaming)

## Monorepo layout

```
backend/           # FastAPI app (`app/…`)
frontend/          # Vite React UI
docker-compose.yml # Optional full stack
```

## Run locally

### 1. Configure LLM provider

Copy backend env config and pick a provider:

```bash
cd backend
cp .env.example .env
```

Recommended default (Groq):

- `LLM_PROVIDER=groq`
- `LLM_BASE_URL=https://api.groq.com/openai/v1`
- `LLM_MODEL=llama-3.1-8b-instant`
- `LLM_API_KEY=<your_groq_api_key>`

Together AI example:

- `LLM_PROVIDER=together`
- `LLM_BASE_URL=https://api.together.xyz/v1`
- `LLM_MODEL=meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo`
- `LLM_API_KEY=<your_together_api_key>`

Ollama fallback (local):

Install Ollama, then pull a model (name must match `LLM_MODEL` if `LLM_PROVIDER=ollama`):

```bash
ollama pull llama3.2
```

### 2. Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

If the backend cannot reach the selected provider, check `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL`.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The dev server proxies `/api` to `http://127.0.0.1:8000`.

## Docker

```bash
docker compose up --build
```

Then:

1. Pull a model into the Ollama container (one-time):

   ```bash
   docker compose exec ollama ollama pull llama3.2
   ```

2. Open `http://localhost:8080` for the UI (`http://localhost:8000/docs` for OpenAPI).

## API overview

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/health` | Liveness + selected LLM reachability + vector count |
| POST | `/api/chat` | Chat (SSE when `stream: true`) |
| POST | `/api/ingest/text` | Index raw text |
| POST | `/api/ingest/file` | Upload `.txt`, `.md`, `.pdf`, `.docx` |
| GET | `/api/retrieve?q=` | Debug retrieval |

## Design notes

- **RAG path** (default): always retrieves top‑k chunks for the user query, injects them with citation instructions, streams tokens from the configured LLM provider.
- **Agent path** (`use_agent: true`): multi-step loop with `TOOL_CALL` JSON lines; tools include `search_knowledgebase` and `calculator`. Optional `http_get` is **off** by default (`AGENT_ENABLE_HTTP_TOOL`).
- **Memory**: in-process deque per `session_id` (swap for Redis for multi-instance).
- **Context window**: soft character budget trims older turns; swap for a real tokenizer per model for hard guarantees.

## License

Example project — use and modify freely.
