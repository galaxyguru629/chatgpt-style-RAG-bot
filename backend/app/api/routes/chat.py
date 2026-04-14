import json
import logging
from collections.abc import AsyncIterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.agent.agent import run_agent_turn
from app.agent.context_window import trim_messages_to_budget
from app.agent.memory import get_memory
from app.agent.prompts import RAG_SYSTEM, build_rag_user_block
from app.config import settings
from app.llm.client import LLMError, get_llm_client
from app.rag.retriever import retrieve
from app.schemas.chat import ChatRequest, ChatResponse, SourceChunk

router = APIRouter(prefix="/chat", tags=["chat"])
_log = logging.getLogger(__name__)


def _chunks_to_sources(chunks) -> list[SourceChunk]:
    return [
        SourceChunk(
            id=c.id,
            text=c.text,
            score=c.distance,
            metadata={k: str(v) for k, v in (c.metadata or {}).items()},
        )
        for c in chunks
    ]


async def _sse_pack(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def _stream_rag_chat(
    session_id: str,
    user_message: str,
    history: list[dict[str, str]],
    top_k: int | None,
) -> AsyncIterator[bytes]:
    llm = get_llm_client()
    k = top_k or settings.retrieval_top_k
    chunks = retrieve(user_message, top_k=k)
    context_pairs = [(str(c.metadata.get("source_id", c.id)), c.text) for c in chunks]
    rag_block = build_rag_user_block(context_pairs) if context_pairs else "No context retrieved."
    sources_payload = [s.model_dump() for s in _chunks_to_sources(chunks)]
    yield (await _sse_pack("sources", {"sources": sources_payload, "session_id": session_id})).encode("utf-8")

    messages: list[dict[str, str]] = [{"role": "system", "content": RAG_SYSTEM}]
    trimmed = trim_messages_to_budget(history, settings.max_context_chars)
    messages.extend(trimmed)
    messages.append({"role": "user", "content": f"{rag_block}\n\nUser question:\n{user_message}"})

    try:
        async for piece in llm.chat_stream(messages):
            yield (await _sse_pack("token", {"t": piece})).encode("utf-8")
    except LLMError as e:
        _log.exception("Stream failed")
        yield (await _sse_pack("error", {"message": str(e)})).encode("utf-8")
    yield (await _sse_pack("done", {})).encode("utf-8")


@router.post("")
async def chat(req: ChatRequest):
    memory = get_memory()
    session_id = memory.ensure_session(req.session_id)
    history = memory.history_as_messages(session_id)
    llm = get_llm_client()

    if req.stream:
        if req.use_agent:

            async def agent_gen():
                memory.append(session_id, "user", req.message)
                text, src_dicts = await run_agent_turn(
                    llm,
                    trim_messages_to_budget(history, settings.max_context_chars),
                    req.message,
                    req.top_k,
                )
                sources = [
                    SourceChunk(
                        id=s["id"],
                        text=s["text"],
                        score=s.get("score"),
                        metadata=s.get("metadata") or {},
                    )
                    for s in src_dicts
                ]
                yield (
                    await _sse_pack(
                        "sources",
                        {"sources": [s.model_dump() for s in sources], "session_id": session_id},
                    )
                ).encode("utf-8")
                step = 48
                for i in range(0, len(text), step):
                    yield (await _sse_pack("token", {"t": text[i : i + step]})).encode("utf-8")
                yield (await _sse_pack("done", {})).encode("utf-8")
                memory.append(session_id, "assistant", text)

            return StreamingResponse(agent_gen(), media_type="text/event-stream")

        async def rag_gen_wrapped():
            memory.append(session_id, "user", req.message)
            full_reply: list[str] = []
            try:
                async for raw in _stream_rag_chat(session_id, req.message, history, req.top_k):
                    yield raw
                    if raw.startswith(b"event: token"):
                        line = raw.decode("utf-8", errors="ignore")
                        for ln in line.splitlines():
                            if ln.startswith("data: "):
                                try:
                                    obj = json.loads(ln[6:])
                                    t = obj.get("t")
                                    if t:
                                        full_reply.append(t)
                                except json.JSONDecodeError:
                                    continue
            finally:
                memory.append(session_id, "assistant", "".join(full_reply))

        return StreamingResponse(rag_gen_wrapped(), media_type="text/event-stream")

    # Non-streaming
    if req.use_agent:
        text, src_dicts = await run_agent_turn(
            llm,
            trim_messages_to_budget(history, settings.max_context_chars),
            req.message,
            req.top_k,
        )
        sources = [
            SourceChunk(
                id=s["id"],
                text=s["text"],
                score=s.get("score"),
                metadata=s.get("metadata") or {},
            )
            for s in src_dicts
        ]
        memory.append(session_id, "user", req.message)
        memory.append(session_id, "assistant", text)
        return ChatResponse(reply=text, sources=sources, session_id=session_id)

    k = req.top_k or settings.retrieval_top_k
    chunks = retrieve(req.message, top_k=k)
    context_pairs = [(str(c.metadata.get("source_id", c.id)), c.text) for c in chunks]
    rag_block = build_rag_user_block(context_pairs) if context_pairs else "No context retrieved."
    messages: list[dict[str, str]] = [{"role": "system", "content": RAG_SYSTEM}]
    messages.extend(trim_messages_to_budget(history, settings.max_context_chars))
    messages.append({"role": "user", "content": f"{rag_block}\n\nUser question:\n{req.message}"})
    try:
        reply = await llm.chat(messages, stream=False)
    except LLMError as e:
        _log.exception("Chat failed")
        reply = f"[Error] {e}"
    memory.append(session_id, "user", req.message)
    memory.append(session_id, "assistant", reply)
    return ChatResponse(reply=reply, sources=_chunks_to_sources(chunks), session_id=session_id)
