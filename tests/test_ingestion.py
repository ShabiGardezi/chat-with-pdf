from langchain_core.documents import Document

from app.services import ingestion


def test_ingest_pdf_attaches_metadata_and_returns_chunk_count(monkeypatch, sample_documents):
    captured = {}

    monkeypatch.setattr(ingestion, "extract_pdf_text", lambda path: sample_documents)
    monkeypatch.setattr(ingestion, "chunk_documents", lambda docs: docs)

    def fake_store(chunks):
        captured["chunks"] = chunks
        return None

    monkeypatch.setattr(ingestion, "create_vector_store", fake_store)

    count = ingestion.ingest_pdf("uploads/ab12cd34.pdf", original_name="report.pdf")

    assert count == len(sample_documents)
    for doc in captured["chunks"]:
        assert doc.metadata["document_id"] == "ab12cd34"
        assert doc.metadata["file_name"] == "report.pdf"


def test_ingest_pdf_defaults_file_name_to_stored_name(monkeypatch):
    doc = Document(page_content="x", metadata={})
    monkeypatch.setattr(ingestion, "extract_pdf_text", lambda path: [doc])
    monkeypatch.setattr(ingestion, "chunk_documents", lambda docs: docs)
    monkeypatch.setattr(ingestion, "create_vector_store", lambda chunks: None)

    ingestion.ingest_pdf("uploads/zzz.pdf")
    assert doc.metadata["file_name"] == "zzz.pdf"
    assert doc.metadata["document_id"] == "zzz"
    assert "conversation_id" not in doc.metadata


def test_ingest_pdf_tags_conversation_id_when_provided(monkeypatch, sample_documents):
    monkeypatch.setattr(ingestion, "extract_pdf_text", lambda path: sample_documents)
    monkeypatch.setattr(ingestion, "chunk_documents", lambda docs: docs)
    monkeypatch.setattr(ingestion, "create_vector_store", lambda chunks: None)

    ingestion.ingest_pdf("uploads/ab12cd34.pdf", original_name="r.pdf", conversation_id="conv-7")
    for doc in sample_documents:
        assert doc.metadata["conversation_id"] == "conv-7"
