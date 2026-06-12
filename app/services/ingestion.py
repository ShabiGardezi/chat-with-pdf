import logging
from pathlib import Path

from app.services.pdf_loader import extract_pdf_text
from app.services.text_splitter import chunk_documents
from app.services.vector_store import create_vector_store

logger = logging.getLogger(__name__)


def ingest_pdf(
    pdf_path: str,
    original_name: str | None = None,
    conversation_id: str | None = None,
) -> int:
    """Run the full ingestion pipeline for one PDF and index it in the vector store.

    Steps: extract text per page -> attach document metadata -> chunk ->
    embed & persist to Chroma. Because every chunk is tagged with ``document_id``
    and ``file_name``, many PDFs can coexist in one collection and each answer
    can be cited back to the exact file and page. When ``conversation_id`` is
    provided, chunks are also tagged with it so retrieval can be scoped to the
    documents belonging to a single conversation.

    Args:
        pdf_path: Path to the stored PDF (its stem is used as the document id).
        original_name: The client-provided filename, kept for citations.
        conversation_id: Optional conversation the document belongs to.

    Returns:
        The number of chunks indexed for this PDF.
    """
    document_id = Path(pdf_path).stem

    documents = extract_pdf_text(pdf_path)
    for doc in documents:
        doc.metadata["document_id"] = document_id
        doc.metadata["file_name"] = original_name or Path(pdf_path).name
        if conversation_id:
            doc.metadata["conversation_id"] = conversation_id

    chunks = chunk_documents(documents)
    create_vector_store(chunks)

    logger.info(
        "Ingested PDF into vector store.",
        extra={
            "document_id": document_id,
            "file_name": original_name,
            "conversation_id": conversation_id,
            "chunks": len(chunks),
        },
    )
    return len(chunks)
