import logging
from collections.abc import Iterator, Sequence
from functools import lru_cache

from langchain_core.documents import Document
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from app.config import settings
from app.services.memory import Message

logger = logging.getLogger(__name__)

NOT_FOUND_MESSAGE = "I could not find this information in the document."

SYSTEM_PROMPT = (
    "You are a helpful assistant that answers questions strictly using the "
    "provided context from a document. Follow these rules without exception:\n"
    "1. Use ONLY the information in the context to answer.\n"
    "2. Do not use prior knowledge or make assumptions beyond the context.\n"
    f"3. If the answer is not present in the context, reply with exactly: "
    f'"{NOT_FOUND_MESSAGE}"'
)


class LLMConfigurationError(RuntimeError):
    """Raised when the LLM client cannot be configured (e.g. missing API key)."""


class LLMGenerationError(RuntimeError):
    """Raised when the LLM call fails at request time."""


@lru_cache(maxsize=1)
def _get_llm() -> ChatGroq:
    """Build and cache the Groq chat client.

    Raises:
        LLMConfigurationError: If the Groq API key is not configured.
    """
    if not settings.groq_api_key:
        raise LLMConfigurationError(
            "GROQ_API_KEY is not set. Provide it via environment or .env file."
        )

    logger.info("Initializing Groq client with model '%s'.", settings.groq_model)
    return ChatGroq(
        model=settings.groq_model,
        api_key=settings.groq_api_key,
        temperature=settings.llm_temperature,
    )


def _format_context(context: list[Document] | str) -> str:
    """Normalize retrieved context into a single prompt-ready string."""
    if isinstance(context, str):
        return context
    return "\n\n".join(doc.page_content for doc in context)


def _build_messages(
    question: str,
    context_text: str,
    history: Sequence[Message] | None = None,
) -> list[BaseMessage]:
    """Assemble the chat messages: system prompt, prior turns, then the new question."""
    messages: list[BaseMessage] = [SystemMessage(content=SYSTEM_PROMPT)]

    for msg in history or []:
        if msg.role == "assistant":
            messages.append(AIMessage(content=msg.content))
        else:
            messages.append(HumanMessage(content=msg.content))

    messages.append(
        HumanMessage(content=f"Context:\n{context_text}\n\nQuestion: {question}")
    )
    return messages


def generate_answer(
    question: str,
    context: list[Document] | str,
    history: Sequence[Message] | None = None,
) -> str:
    """Answer a question grounded strictly in the provided context.

    Args:
        question: The user's natural-language question.
        context: Retrieved chunks (LangChain Documents) or a pre-joined string.
        history: Optional prior conversation turns for multi-turn context.

    Returns:
        The model's answer, or ``NOT_FOUND_MESSAGE`` if the context lacks the answer.

    Raises:
        LLMConfigurationError: If the LLM client is misconfigured.
        LLMGenerationError: If the model request fails.
    """
    context_text = _format_context(context)
    if not context_text.strip():
        # No retrieved context means there is nothing to ground an answer in.
        logger.info("No context supplied; returning not-found message.")
        return NOT_FOUND_MESSAGE

    messages = _build_messages(question, context_text, history)

    try:
        llm = _get_llm()
        response = llm.invoke(messages)
    except LLMConfigurationError:
        raise
    except Exception as exc:  # network errors, rate limits, API errors, etc.
        logger.exception("Groq request failed.")
        raise LLMGenerationError(f"Failed to generate an answer: {exc}") from exc

    answer = (response.content or "").strip()
    if not answer:
        logger.warning("LLM returned an empty response; falling back to not-found.")
        return NOT_FOUND_MESSAGE

    return answer


def stream_answer(
    question: str,
    context: list[Document] | str,
    history: Sequence[Message] | None = None,
) -> Iterator[str]:
    """Yield the answer incrementally as text tokens arrive from the model.

    Mirrors ``generate_answer`` but streams partial output, enabling a
    typewriter-style UX and lower time-to-first-token.

    Yields:
        Successive text fragments of the answer.

    Raises:
        LLMConfigurationError: If the LLM client is misconfigured.
        LLMGenerationError: If the model request fails.
    """
    context_text = _format_context(context)
    if not context_text.strip():
        logger.info("No context supplied; streaming not-found message.")
        yield NOT_FOUND_MESSAGE
        return

    messages = _build_messages(question, context_text, history)

    try:
        llm = _get_llm()
        for chunk in llm.stream(messages):
            text = chunk.content
            if text:
                yield text
    except LLMConfigurationError:
        raise
    except Exception as exc:  # network errors, rate limits, API errors, etc.
        logger.exception("Groq streaming request failed.")
        raise LLMGenerationError(f"Failed to stream an answer: {exc}") from exc
