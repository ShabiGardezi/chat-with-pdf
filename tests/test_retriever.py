from app.services import retriever


class _FakeRetriever:
    def __init__(self, captured):
        self._captured = captured

    def invoke(self, question):
        self._captured["question"] = question
        return []


class _FakeStore:
    def __init__(self, captured):
        self._captured = captured

    def as_retriever(self, search_kwargs):
        self._captured["search_kwargs"] = search_kwargs
        return _FakeRetriever(self._captured)


def test_retrieve_without_conversation_id_has_no_filter(monkeypatch):
    captured = {}
    monkeypatch.setattr(retriever, "get_vector_store", lambda: _FakeStore(captured))

    retriever.retrieve_context("hello")

    assert "filter" not in captured["search_kwargs"]
    assert "k" in captured["search_kwargs"]


def test_retrieve_with_conversation_id_scopes_filter(monkeypatch):
    captured = {}
    monkeypatch.setattr(retriever, "get_vector_store", lambda: _FakeStore(captured))

    retriever.retrieve_context("hello", conversation_id="conv-9")

    assert captured["search_kwargs"]["filter"] == {"conversation_id": "conv-9"}
