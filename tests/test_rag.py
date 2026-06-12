from langchain_core.documents import Document

from app.services import rag
from app.services.memory import ConversationMemory


def _patch_memory(monkeypatch) -> ConversationMemory:
    memory = ConversationMemory(max_messages=10)
    monkeypatch.setattr(rag, "get_memory", lambda: memory)
    return memory


def test_answer_question_generates_session_and_persists_turn(monkeypatch, sample_documents):
    memory = _patch_memory(monkeypatch)
    monkeypatch.setattr(rag, "retrieve_context", lambda q, conversation_id=None: sample_documents)
    monkeypatch.setattr(rag, "generate_answer", lambda q, c, history: "the answer")

    result = rag.answer_question("what is this?")

    assert result.answer == "the answer"
    assert result.chunks == sample_documents
    assert result.session_id  # auto-generated

    history = memory.get(result.session_id)
    assert [(m.role, m.content) for m in history] == [
        ("user", "what is this?"),
        ("assistant", "the answer"),
    ]


def test_answer_question_reuses_session_and_passes_history(monkeypatch, sample_documents):
    memory = _patch_memory(monkeypatch)
    memory.add("sess-1", "user", "previous")
    monkeypatch.setattr(rag, "retrieve_context", lambda q, conversation_id=None: sample_documents)

    seen_history = {}

    def fake_generate(q, c, history):
        seen_history["len"] = len(history)
        return "answer 2"

    monkeypatch.setattr(rag, "generate_answer", fake_generate)

    result = rag.answer_question("follow up", session_id="sess-1")

    assert result.session_id == "sess-1"
    assert seen_history["len"] == 1  # the prior message was passed in
    assert len(memory.get("sess-1")) == 3


def test_answer_question_passes_conversation_id_to_retrieval(monkeypatch, sample_documents):
    _patch_memory(monkeypatch)
    seen = {}

    def fake_retrieve(q, conversation_id=None):
        seen["conversation_id"] = conversation_id
        return sample_documents

    monkeypatch.setattr(rag, "retrieve_context", fake_retrieve)
    monkeypatch.setattr(rag, "generate_answer", lambda q, c, history: "ans")

    rag.answer_question("q?", session_id="s", conversation_id="conv-42")
    assert seen["conversation_id"] == "conv-42"


def test_stream_question_persists_after_consumption(monkeypatch):
    memory = _patch_memory(monkeypatch)
    monkeypatch.setattr(rag, "retrieve_context", lambda q, conversation_id=None: [Document(page_content="c")])
    monkeypatch.setattr(rag, "stream_answer", lambda q, c, history: iter(["a", "b"]))

    handle = rag.stream_question("hi", session_id="s")

    # Memory not written until the stream is consumed.
    assert memory.get("s") == []

    tokens = list(handle.tokens)
    assert tokens == ["a", "b"]

    history = memory.get("s")
    assert [(m.role, m.content) for m in history] == [("user", "hi"), ("assistant", "ab")]
