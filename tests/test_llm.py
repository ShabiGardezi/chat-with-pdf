import pytest

from app.services import llm
from app.services.llm import (
    NOT_FOUND_MESSAGE,
    LLMGenerationError,
    generate_answer,
    stream_answer,
)
from app.services.memory import Message


class _FakeMessage:
    def __init__(self, content):
        self.content = content


class _FakeLLM:
    def __init__(self, content="The answer.", chunks=None, error=None):
        self._content = content
        self._chunks = chunks or ["The ", "answer."]
        self._error = error

    def invoke(self, messages):
        if self._error:
            raise self._error
        return _FakeMessage(self._content)

    def stream(self, messages):
        if self._error:
            raise self._error
        for c in self._chunks:
            yield _FakeMessage(c)


def test_empty_context_returns_not_found():
    assert generate_answer("q?", "") == NOT_FOUND_MESSAGE
    assert generate_answer("q?", []) == NOT_FOUND_MESSAGE


def test_build_messages_includes_history_and_question():
    history = [Message("user", "earlier q"), Message("assistant", "earlier a")]
    messages = llm._build_messages("new q", "some context", history)

    # system + 2 history + 1 new question
    assert len(messages) == 4
    assert "some context" in messages[-1].content
    assert "new q" in messages[-1].content


def test_generate_answer_success(monkeypatch):
    monkeypatch.setattr(llm, "_get_llm", lambda: _FakeLLM(content="Grounded reply."))
    assert generate_answer("q?", "context") == "Grounded reply."


def test_generate_answer_empty_model_response_falls_back(monkeypatch):
    monkeypatch.setattr(llm, "_get_llm", lambda: _FakeLLM(content="   "))
    assert generate_answer("q?", "context") == NOT_FOUND_MESSAGE


def test_generate_answer_wraps_errors(monkeypatch):
    monkeypatch.setattr(llm, "_get_llm", lambda: _FakeLLM(error=RuntimeError("boom")))
    with pytest.raises(LLMGenerationError):
        generate_answer("q?", "context")


def test_stream_answer_yields_tokens(monkeypatch):
    monkeypatch.setattr(llm, "_get_llm", lambda: _FakeLLM(chunks=["a", "b", "c"]))
    assert list(stream_answer("q?", "context")) == ["a", "b", "c"]


def test_stream_answer_empty_context_yields_not_found():
    assert list(stream_answer("q?", "")) == [NOT_FOUND_MESSAGE]
