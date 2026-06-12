from langchain_core.documents import Document

from app.services import text_splitter


def test_empty_input_returns_empty_list():
    assert text_splitter.chunk_documents([]) == []


def test_chunks_preserve_metadata_and_split_long_text(monkeypatch):
    # Force tiny chunks so a single page produces multiple chunks deterministically.
    monkeypatch.setattr(text_splitter.settings, "chunk_size", 20, raising=False)
    monkeypatch.setattr(text_splitter.settings, "chunk_overlap", 5, raising=False)

    long_text = "word " * 50
    docs = [Document(page_content=long_text, metadata={"source": "x.pdf", "page": 7})]

    chunks = text_splitter.chunk_documents(docs)

    assert len(chunks) > 1
    assert all(c.metadata["page"] == 7 for c in chunks)
    assert all(c.metadata["source"] == "x.pdf" for c in chunks)
