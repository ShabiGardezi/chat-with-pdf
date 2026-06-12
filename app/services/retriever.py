import logging

from langchain_core.documents import Document

from app.config import settings
from app.services.vector_store import get_vector_store

logger = logging.getLogger(__name__)


def retrieve_context(
    question: str,
    conversation_id: str | None = None,
) -> list[Document]:
    """Retrieve the most relevant document chunks for a question.

    Wraps the Chroma store as a LangChain retriever configured to return the
    top ``settings.similarity_search_k`` (4) chunks ranked by semantic similarity.
    When ``conversation_id`` is provided, the search is restricted to chunks
    tagged with that conversation, so a chat only sees its own documents.

    Args:
        question: The user's natural-language question.
        conversation_id: Optional conversation to scope the search to.

    Returns:
        The top-K relevant chunks, each retaining its source/page metadata.
    """
    search_kwargs: dict = {"k": settings.similarity_search_k}
    if conversation_id:
        search_kwargs["filter"] = {"conversation_id": conversation_id}

    retriever = get_vector_store().as_retriever(search_kwargs=search_kwargs)
    chunks = retriever.invoke(question)
    logger.info(
        "Retrieved %d chunk(s) for the question.",
        len(chunks),
        extra={"conversation_id": conversation_id},
    )
    return chunks
