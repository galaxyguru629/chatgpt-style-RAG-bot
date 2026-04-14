"""Multi-step agent: plan/act with tool observations until final answer."""

from __future__ import annotations

import logging
from typing import Any

from app.agent.prompts import AGENT_SYSTEM, merge_agent_observation
from app.agent.tools import dispatch_tool, parse_tool_call
from app.config import settings
from app.llm.client import LLMClient, LLMError

_log = logging.getLogger(__name__)


async def run_agent_turn(
    llm: LLMClient,
    prior_messages: list[dict[str, str]],
    user_message: str,
    top_k: int | None,
) -> tuple[str, list[dict[str, Any]]]:
    """Returns final assistant text and aggregated source metadata for citations."""
    messages: list[dict[str, str]] = [
        {"role": "system", "content": AGENT_SYSTEM},
        *prior_messages,
        {"role": "user", "content": user_message},
    ]
    sources_meta: list[dict[str, Any]] = []
    for step in range(settings.agent_max_steps):
        try:
            assistant = await llm.chat(messages, stream=False)
        except LLMError as e:
            _log.exception("LLM failure in agent step %s", step)
            return f"[Error talking to LLM] {e}", sources_meta

        call = parse_tool_call(assistant)
        if not call:
            return assistant.strip(), sources_meta

        _log.info("Agent tool step=%s tool=%s", step, call.get("tool"))
        obs, chunks = await dispatch_tool(call, default_top_k=top_k)
        for c in chunks:
            sources_meta.append(
                {
                    "id": c.id,
                    "text": c.text,
                    "score": c.distance,
                    "metadata": {k: str(v) for k, v in (c.metadata or {}).items()},
                }
            )
        messages.append({"role": "assistant", "content": assistant})
        messages.append(merge_agent_observation(obs))

    return "Agent stopped after maximum tool steps.", sources_meta
