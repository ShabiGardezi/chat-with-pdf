import json
import logging
from collections.abc import Iterator

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse
from langchain_core.documents import Document

from app.schemas.chat import ChatRequest, ChatResponse, Citation
from app.services.llm import LLMConfigurationError, LLMGenerationError
from app.services.rag import answer_question, stream_question

logger = logging.getLogger(__name__)

router = APIRouter(tags=["chat"])

SNIPPET_MAX_CHARS = 240


def _build_citations(chunks: list[Document]) -> list[Citation]:
    """Convert retrieved chunks into user-facing citations with page numbers."""
    citations: list[Citation] = []
    for chunk in chunks:
        snippet = chunk.page_content.strip().replace("\n", " ")
        if len(snippet) > SNIPPET_MAX_CHARS:
            snippet = snippet[:SNIPPET_MAX_CHARS].rstrip() + "..."
        citations.append(
            Citation(
                file_name=chunk.metadata.get("file_name"),
                source=chunk.metadata.get("source"),
                page=chunk.metadata.get("page"),
                snippet=snippet,
            )
        )
    return citations


def _llm_http_error(exc: Exception) -> HTTPException:
    """Map internal LLM exceptions to appropriate HTTP errors."""
    if isinstance(exc, LLMConfigurationError):
        logger.error("LLM not configured: %s", exc)
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The answering service is not configured.",
        )
    logger.error("LLM generation failed: %s", exc)
    return HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail="Failed to generate an answer. Please try again.",
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """Answer a question about the uploaded PDF(s) using the RAG pipeline.

    Flow: question -> retrieve relevant chunks -> generate grounded answer ->
    return the answer with source citations (file + page). Pass ``session_id``
    from a previous response to continue a multi-turn conversation.
    """
    try:
        result = answer_question(
            request.question,
            session_id=request.session_id,
            conversation_id=request.conversation_id,
        )
    except (LLMConfigurationError, LLMGenerationError) as exc:
        raise _llm_http_error(exc) from exc

    return ChatResponse(
        answer=result.answer,
        sources=_build_citations(result.chunks),
        session_id=result.session_id,
    )


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest) -> StreamingResponse:
    """Stream the answer token-by-token as Server-Sent Events (SSE).

    Event sequence:
    - ``event: metadata`` once, carrying ``session_id`` and ``sources``.
    - ``event: token`` repeatedly, each carrying a text fragment.
    - ``event: done`` to signal completion (or ``event: error`` on failure).
    """
    try:
        handle = stream_question(
            request.question,
            session_id=request.session_id,
            conversation_id=request.conversation_id,
        )
    except (LLMConfigurationError, LLMGenerationError) as exc:
        raise _llm_http_error(exc) from exc

    citations = [c.model_dump() for c in _build_citations(handle.chunks)]

    def event_stream() -> Iterator[str]:
        metadata = {"session_id": handle.session_id, "sources": citations}
        yield f"event: metadata\ndata: {json.dumps(metadata)}\n\n"
        try:
            for token in handle.tokens:
                yield f"event: token\ndata: {json.dumps({'text': token})}\n\n"
        except (LLMConfigurationError, LLMGenerationError) as exc:
            logger.error("Streaming failed mid-response: %s", exc)
            yield f"event: error\ndata: {json.dumps({'detail': 'generation failed'})}\n\n"
            return
        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
