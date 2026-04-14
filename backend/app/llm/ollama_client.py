"""Async Ollama HTTP client with retries (open-source models, local inference)."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, AsyncIterator

import httpx

from app.config import settings

_log = logging.getLogger(__name__)


class OllamaError(RuntimeError):
    pass


class OllamaClient:
    def __init__(self) -> None:
        self._base = settings.ollama_base_url.rstrip("/")
        self._model = settings.ollama_model
        self._timeout = httpx.Timeout(settings.request_timeout_s)

    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get(f"{self._base}/api/tags")
                return r.status_code == 200
        except Exception as e:
            _log.warning("Ollama health check failed: %s", e)
            return False

    async def chat(
        self,
        messages: list[dict[str, str]],
        stream: bool = False,
    ) -> str:
        last_err: Exception | None = None
        delay = 0.5
        for attempt in range(settings.max_retries):
            try:
                return await self._chat_once(messages, stream=False)
            except (httpx.HTTPError, OllamaError) as e:
                last_err = e
                _log.warning("Ollama chat attempt %s failed: %s", attempt + 1, e)
                if attempt + 1 < settings.max_retries:
                    await asyncio.sleep(delay)
                    delay = min(delay * 2, 8.0)
        raise OllamaError(str(last_err) if last_err else "Unknown Ollama failure")

    async def _chat_once(
        self,
        messages: list[dict[str, str]],
        stream: bool,
    ) -> str:
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "stream": stream,
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            r = await client.post(f"{self._base}/api/chat", json=payload)
            if r.status_code != 200:
                raise OllamaError(f"Ollama error {r.status_code}: {r.text}")
            data = r.json()
            msg = data.get("message") or {}
            content = msg.get("content")
            if not content:
                raise OllamaError("Empty response from Ollama")
            return content

    async def chat_stream(
        self,
        messages: list[dict[str, str]],
    ) -> AsyncIterator[str]:
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "stream": True,
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            async with client.stream("POST", f"{self._base}/api/chat", json=payload) as resp:
                if resp.status_code != 200:
                    body = await resp.aread()
                    raise OllamaError(f"Ollama stream error {resp.status_code}: {body.decode()}")
                async for line in resp.aiter_lines():
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    msg = obj.get("message") or {}
                    piece = msg.get("content")
                    if piece:
                        yield piece
                    if obj.get("done"):
                        break


_client: OllamaClient | None = None


def get_ollama_client() -> OllamaClient:
    global _client
    if _client is None:
        _client = OllamaClient()
    return _client
