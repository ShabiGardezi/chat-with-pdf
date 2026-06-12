import logging
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document

logger = logging.getLogger(__name__)


def extract_pdf_text(pdf_path: str) -> list[Document]:
    """Load a PDF from disk and return its pages as LangChain Document objects.

    PyPDFLoader returns one Document per page, each carrying the extracted text in
    ``page_content`` and source/page details in ``metadata``.

    Args:
        pdf_path: Filesystem path to the PDF to read.

    Returns:
        A list of LangChain ``Document`` objects, one per page.

    Raises:
        FileNotFoundError: If no file exists at ``pdf_path``.
        ValueError: If the PDF contains no extractable pages.
        RuntimeError: If the file cannot be parsed as a PDF.
    """
    path = Path(pdf_path)
    if not path.is_file():
        logger.error("PDF not found at path: %s", pdf_path)
        raise FileNotFoundError(f"No PDF found at: {pdf_path}")

    logger.info("Loading PDF: %s", pdf_path)
    try:
        loader = PyPDFLoader(str(path))
        documents = loader.load()
    except Exception as exc:  # surface a clean error instead of a raw parser traceback
        logger.exception("Failed to parse PDF: %s", pdf_path)
        raise RuntimeError(f"Could not parse PDF '{pdf_path}': {exc}") from exc

    if not documents:
        logger.warning("No extractable pages found in PDF: %s", pdf_path)
        raise ValueError(f"PDF '{pdf_path}' contains no extractable text.")

    logger.info("Extracted %d page(s) from %s", len(documents), pdf_path)
    return documents
