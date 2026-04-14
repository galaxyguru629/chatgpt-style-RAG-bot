"""In-memory conversation store per session.

Trade-off: simple and fast for single-node deploy; use Redis + TTL for horizontal scale.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from threading import Lock
from uuid import uuid4


@dataclass
class ChatTurn:
    role: str
    content: str


class ConversationMemory:
    def __init__(self, max_messages: int) -> None:
        self._max = max_messages
        self._sessions: dict[str, deque[ChatTurn]] = {}
        self._lock = Lock()

    def ensure_session(self, session_id: str | None) -> str:
        sid = session_id or str(uuid4())
        with self._lock:
            if sid not in self._sessions:
                self._sessions[sid] = deque(maxlen=self._max)
        return sid

    def append(self, session_id: str, role: str, content: str) -> None:
        with self._lock:
            dq = self._sessions.setdefault(session_id, deque(maxlen=self._max))
            dq.append(ChatTurn(role=role, content=content))

    def history_as_messages(self, session_id: str) -> list[dict[str, str]]:
        with self._lock:
            dq = self._sessions.get(session_id)
            if not dq:
                return []
            return [{"role": t.role, "content": t.content} for t in dq]


_memory: ConversationMemory | None = None


def get_memory() -> ConversationMemory:
    global _memory
    if _memory is None:
        from app.config import settings

        _memory = ConversationMemory(max_messages=settings.max_history_messages)
    return _memory
