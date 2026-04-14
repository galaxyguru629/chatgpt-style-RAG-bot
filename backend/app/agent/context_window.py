"""Soft context budget: trim oldest turns to stay within a character ceiling.

This is not token-accurate (no tokenizer for all models). For production hardening,
use the target model's tokenizer or request max_tokens from Ollama metadata.
"""

from __future__ import annotations


def trim_messages_to_budget(
    messages: list[dict[str, str]],
    max_chars: int,
    reserve_for_reply: int = 4000,
) -> list[dict[str, str]]:
    budget = max(1024, max_chars - reserve_for_reply)
    # Always keep the first system message if present
    if not messages:
        return messages
    out: list[dict[str, str]] = []
    total = 0
    for m in reversed(messages):
        piece = m.get("content") or ""
        add_len = len(piece) + 8
        if total + add_len > budget and out:
            break
        out.append(m)
        total += add_len
    out.reverse()
    if out and out[0].get("role") == "system":
        return out
    # If we dropped the system message, recover from original head
    sys_msgs = [m for m in messages if m.get("role") == "system"]
    rest = [m for m in out if m.get("role") != "system"]
    return (sys_msgs[:1] + rest) if sys_msgs else out
