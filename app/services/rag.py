import logging
import uuid
from collections.abc import Iterator
from dataclasses import dataclass, field

from langchain_core.documents import Document

from app.services.llm import generate_answer, stream_answer
from app.services.memory import get_memory
from app.services.retriever import retrieve_context

logger = logging.getLogger(__name__)


@dataclass
class RagResult:
    answer: str
    chunks: list[Document]
    session_id: str


@dataclass
class StreamHandle:
    session_id: str
    chunks: list[Document]
    tokens: Iterator[str] = field(repr=False)


def _ensure_session(session_id: str | None) -> str:
    return session_id or uuid.uuid4().hex


def answer_question(
    question: str,
    session_id: str | None = None,
    conversation_id: str | None = None,
) -> RagResult:
    """Retrieve context, answer with conversation history, and persist the turn.

    When ``conversation_id`` is given, retrieval is scoped to that conversation's
    documents so the answer is grounded only in the PDFs uploaded to this chat.
    """
    session_id = _ensure_session(session_id)
    memory = get_memory()

    chunks = retrieve_context(question, conversation_id=conversation_id)
    history = memory.get(session_id)

    answer = generate_answer(question, chunks, history=history)

    memory.add(session_id, "user", question)
    memory.add(session_id, "assistant", answer)

    logger.info(
        "Answered question.",
        extra={"session_id": session_id, "num_sources": len(chunks)},
    )
    return RagResult(answer=answer, chunks=chunks, session_id=session_id)


def stream_question(
    question: str,
    session_id: str | None = None,
    conversation_id: str | None = None,
) -> StreamHandle:
    """Like :func:`answer_question` but streams the answer token-by-token.

    The returned ``tokens`` iterator yields text fragments; once it is fully
    consumed, the complete turn (question + answer) is written to memory.
    When ``conversation_id`` is given, retrieval is scoped to that conversation.
    """
    session_id = _ensure_session(session_id)
    memory = get_memory()

    chunks = retrieve_context(question, conversation_id=conversation_id)
    history = memory.get(session_id)

    def token_iterator() -> Iterator[str]:
        collected: list[str] = []
        for token in stream_answer(question, chunks, history=history):
            collected.append(token)
            yield token
        # Persist only after the full answer has streamed successfully.
        memory.add(session_id, "user", question)
        memory.add(session_id, "assistant", "".join(collected))
        logger.info(
            "Streamed answer complete.",
            extra={"session_id": session_id, "num_sources": len(chunks)},
        )

    return StreamHandle(session_id=session_id, chunks=chunks, tokens=token_iterator())
