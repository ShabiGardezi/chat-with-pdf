import logging
import threading
from collections import defaultdict, deque
from dataclasses import dataclass
from functools import lru_cache

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Message:
    role: str  # "user" or "assistant"
    content: str


class ConversationMemory:
    """Thread-safe, in-process store of recent messages per conversation.

    Each session keeps only the most recent ``max_messages`` turns (a bounded
    ``deque``) so memory usage stays flat regardless of how long a chat runs.

    NOTE: this is process-local and ephemeral. For multi-replica or durable
    deployments, swap this implementation for Redis/a database behind the same
    interface (get/add/clear) — callers do not need to change.
    """

    def __init__(self, max_messages: int) -> None:
        self._max_messages = max_messages
        self._store: dict[str, deque[Message]] = defaultdict(
            lambda: deque(maxlen=max_messages)
        )
        self._lock = threading.Lock()

    def get(self, session_id: str) -> list[Message]:
        with self._lock:
            return list(self._store[session_id])

    def add(self, session_id: str, role: str, content: str) -> None:
        with self._lock:
            self._store[session_id].append(Message(role=role, content=content))

    def clear(self, session_id: str) -> None:
        with self._lock:
            self._store.pop(session_id, None)
        logger.info("Cleared conversation memory.", extra={"session_id": session_id})


@lru_cache(maxsize=1)
def get_memory() -> ConversationMemory:
    """Return the process-wide conversation memory singleton."""
    return ConversationMemory(max_messages=settings.max_history_messages)
