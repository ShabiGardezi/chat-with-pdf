import os

import pytest

# Ensure tests never accidentally require a real key / external services.
os.environ.setdefault("GROQ_API_KEY", "test-key")
os.environ.setdefault("LOG_JSON", "false")

from langchain_core.documents import Document  # noqa: E402


@pytest.fixture
def sample_documents() -> list[Document]:
    return [
        Document(page_content="Page one text.", metadata={"source": "uploads/x.pdf", "page": 0}),
        Document(page_content="Page two text.", metadata={"source": "uploads/x.pdf", "page": 1}),
    ]
