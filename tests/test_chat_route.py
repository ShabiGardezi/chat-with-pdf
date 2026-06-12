from fastapi.testclient import TestClient
from langchain_core.documents import Document

from app.main import app
from app.routes import chat as chat_route
from app.services.rag import RagResult

client = TestClient(app)


def test_chat_returns_answer_with_citations(monkeypatch):
    chunks = [
        Document(
            page_content="Net revenue grew 18% this year.",
            metadata={"file_name": "report.pdf", "source": "uploads/x.pdf", "page": 2},
        )
    ]
    monkeypatch.setattr(
        chat_route,
        "answer_question",
        lambda q, session_id=None, conversation_id=None: RagResult(
            answer="Revenue grew.", chunks=chunks, session_id="sess-9"
        ),
    )

    resp = client.post("/chat", json={"question": "How did revenue do?"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["answer"] == "Revenue grew."
    assert body["session_id"] == "sess-9"
    assert body["sources"][0]["page"] == 2
    assert body["sources"][0]["file_name"] == "report.pdf"
    assert body["sources"][0]["snippet"]


def test_chat_rejects_empty_question():
    resp = client.post("/chat", json={"question": ""})
    assert resp.status_code == 422


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
