"""Provider-agnostic async LLM client (Groq, Together, Ollama)."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, AsyncIterator, Literal

import httpx

from app.config import settings

LLMProvider = Literal["groq", "together", "ollama"]

_log = logging.getLogger(__name__)


class LLMError(RuntimeError):
    pass


class LLMClient:
    def __init__(self) -> None:
        self._provider: LLMProvider = settings.llm_provider
        self._model = settings.llm_model
        self._timeout = httpx.Timeout(settings.request_timeout_s)

    @property
    def provider(self) -> LLMProvider:
        return self._provider

    @property
    def model(self) -> str:
        return self._model

    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                if self._provider == "ollama":
                    r = await client.get(f"{settings.ollama_base_url.rstrip('/')}/api/tags")
                    return r.status_code == 200

                if not settings.llm_api_key:
                    return False

                headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
                if self._provider == "groq":
                    r = await client.get("https://api.groq.com/openai/v1/models", headers=headers)
                    return r.status_code == 200
                if self._provider == "together":
                    r = await client.get("https://api.together.xyz/v1/models", headers=headers)
                    return r.status_code == 200
                return False
        except Exception as e:
            _log.warning("LLM health check failed for provider=%s: %s", self._provider, e)
            return False

    async def chat(self, messages: list[dict[str, str]], stream: bool = False) -> str:
        del stream  # stream path uses chat_stream()
        last_err: Exception | None = None
        delay = 0.5
        for attempt in range(settings.max_retries):
            try:
                return await self._chat_once(messages)
            except (httpx.HTTPError, LLMError) as e:
                last_err = e
                _log.warning("LLM chat attempt %s failed: %s", attempt + 1, e)
                if attempt + 1 < settings.max_retries:
                    await asyncio.sleep(delay)
                    delay = min(delay * 2, 8.0)
        raise LLMError(str(last_err) if last_err else "Unknown LLM failure")

    async def _chat_once(self, messages: list[dict[str, str]]) -> str:
        if self._provider == "ollama":
            return await self._ollama_chat_once(messages)
        return await self._openai_compatible_chat_once(messages)

    async def _ollama_chat_once(self, messages: list[dict[str, str]]) -> str:
        payload: dict[str, Any] = {"model": self._model, "messages": messages, "stream": False}
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            r = await client.post(f"{settings.ollama_base_url.rstrip('/')}/api/chat", json=payload)
            if r.status_code != 200:
                raise LLMError(f"Ollama error {r.status_code}: {r.text}")
            data = r.json()
            content = ((data.get("message") or {}).get("content") or "").strip()
            if not content:
                raise LLMError("Empty response from Ollama")
            return content

    async def _openai_compatible_chat_once(self, messages: list[dict[str, str]]) -> str:
        base = settings.llm_base_url.rstrip("/")
        headers = {
            "Authorization": f"Bearer {settings.llm_api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {"model": self._model, "messages": messages, "stream": False}
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            r = await client.post(f"{base}/chat/completions", headers=headers, json=payload)
            if r.status_code != 200:
                raise LLMError(f"{self._provider} error {r.status_code}: {r.text}")
            data = r.json()
            choices = data.get("choices") or []
            content = (((choices[0] if choices else {}).get("message") or {}).get("content") or "").strip()
            if not content:
                raise LLMError(f"Empty response from {self._provider}")
            return content

    async def chat_stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        if self._provider == "ollama":
            async for piece in self._ollama_chat_stream(messages):
                yield piece
            return
        async for piece in self._openai_compatible_chat_stream(messages):
            yield piece

    async def _ollama_chat_stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        payload: dict[str, Any] = {"model": self._model, "messages": messages, "stream": True}
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            async with client.stream(
                "POST",
                f"{settings.ollama_base_url.rstrip('/')}/api/chat",
                json=payload,
            ) as resp:
                if resp.status_code != 200:
                    body = await resp.aread()
                    raise LLMError(f"Ollama stream error {resp.status_code}: {body.decode()}")
                async for line in resp.aiter_lines():
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    piece = (obj.get("message") or {}).get("content")
                    if piece:
                        yield piece
                    if obj.get("done"):
                        break

    async def _openai_compatible_chat_stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        base = settings.llm_base_url.rstrip("/")
        headers = {
            "Authorization": f"Bearer {settings.llm_api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {"model": self._model, "messages": messages, "stream": True}
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            async with client.stream("POST", f"{base}/chat/completions", headers=headers, json=payload) as resp:
                if resp.status_code != 200:
                    body = await resp.aread()
                    raise LLMError(f"{self._provider} stream error {resp.status_code}: {body.decode()}")
                async for line in resp.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if not data or data == "[DONE]":
                        break
                    try:
                        obj = json.loads(data)
                    except json.JSONDecodeError:
                        continue
                    choices = obj.get("choices") or []
                    delta = (choices[0] if choices else {}).get("delta") or {}
                    piece = delta.get("content")
                    if piece:
                        yield piece


_client: LLMClient | None = None


def get_llm_client() -> LLMClient:
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
