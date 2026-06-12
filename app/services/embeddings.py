import logging
from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings

from app.config import settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_embeddings_model() -> HuggingFaceEmbeddings:
    """Return a process-wide singleton embedding model.

    The model weights are loaded into memory only on the first call; ``lru_cache``
    then returns that same instance for every subsequent call. Loading a
    sentence-transformers model is expensive, so reusing one instance avoids
    repeated disk reads and redundant memory allocation.

    Returns:
        A ready-to-use ``HuggingFaceEmbeddings`` wrapper around
        ``sentence-transformers/all-MiniLM-L6-v2``.
    """
    logger.info("Loading embedding model: %s", settings.embedding_model_name)
    model = HuggingFaceEmbeddings(model_name=settings.embedding_model_name)
    logger.info("Embedding model loaded.")
    return model
