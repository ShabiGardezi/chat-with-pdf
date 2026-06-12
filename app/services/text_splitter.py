import logging

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import settings

logger = logging.getLogger(__name__)


def chunk_documents(documents: list[Document]) -> list[Document]:
    """Split page-level Documents into smaller, overlapping text chunks.

    Uses RecursiveCharacterTextSplitter, which tries to break on natural
    boundaries (paragraphs, then lines, then sentences, then words) so chunks
    stay semantically coherent instead of being cut mid-thought.

    Args:
        documents: LangChain Documents to split (e.g. one per PDF page).

    Returns:
        A list of chunked Documents; each chunk inherits its parent's metadata.
    """
    if not documents:
        logger.warning("chunk_documents received no documents; returning empty list.")
        return []

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    chunks = splitter.split_documents(documents)
    logger.info("Split %d document(s) into %d chunk(s).", len(documents), len(chunks))
    return chunks
