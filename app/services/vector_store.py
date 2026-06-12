import logging
from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.documents import Document

from app.config import settings
from app.services.embeddings import get_embeddings_model

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_vector_store() -> Chroma:
    """Return a singleton Chroma store, loading the persisted DB if one exists.

    Chroma automatically reads any existing collection from ``persist_directory``
    on construction, so the same call both *creates* a fresh store and *loads*
    an already-populated one. Caching keeps a single client/connection per process.
    """
    settings.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
    logger.info(
        "Opening Chroma collection '%s' at %s",
        settings.chroma_collection_name,
        settings.chroma_persist_dir,
    )
    return Chroma(
        collection_name=settings.chroma_collection_name,
        embedding_function=get_embeddings_model(),
        persist_directory=str(settings.chroma_persist_dir),
    )


def create_vector_store(chunks: list[Document]) -> Chroma:
    """Embed the given chunks and persist them (text + metadata + vectors) to Chroma.

    Args:
        chunks: Chunked LangChain Documents to index.

    Returns:
        The Chroma store containing the newly added documents.

    Raises:
        ValueError: If ``chunks`` is empty.
    """
    if not chunks:
        logger.warning("create_vector_store received no chunks.")
        raise ValueError("Cannot create a vector store from an empty chunk list.")

    store = get_vector_store()
    store.add_documents(chunks)
    logger.info("Added %d chunk(s) to the vector store.", len(chunks))
    return store


def similarity_search(query: str, k: int | None = None) -> list[Document]:
    """Return the chunks most semantically similar to ``query``.

    Args:
        query: Natural-language search text.
        k: Number of results to return; defaults to ``settings.similarity_search_k``.

    Returns:
        The top-``k`` matching Documents (with their original metadata).
    """
    top_k = k if k is not None else settings.similarity_search_k
    store = get_vector_store()
    results = store.similarity_search(query, k=top_k)
    logger.info("Similarity search returned %d result(s) for query.", len(results))
    return results
