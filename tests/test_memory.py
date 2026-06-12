from app.services.memory import ConversationMemory


def test_add_and_get_messages():
    memory = ConversationMemory(max_messages=10)
    memory.add("s1", "user", "hi")
    memory.add("s1", "assistant", "hello")

    history = memory.get("s1")
    assert [(m.role, m.content) for m in history] == [
        ("user", "hi"),
        ("assistant", "hello"),
    ]


def test_history_is_bounded_to_max_messages():
    memory = ConversationMemory(max_messages=2)
    memory.add("s1", "user", "1")
    memory.add("s1", "assistant", "2")
    memory.add("s1", "user", "3")

    history = memory.get("s1")
    assert len(history) == 2
    assert history[0].content == "2"  # oldest dropped
    assert history[1].content == "3"


def test_sessions_are_isolated():
    memory = ConversationMemory(max_messages=10)
    memory.add("a", "user", "for a")
    memory.add("b", "user", "for b")

    assert len(memory.get("a")) == 1
    assert memory.get("a")[0].content == "for a"
    assert memory.get("b")[0].content == "for b"


def test_clear_removes_session():
    memory = ConversationMemory(max_messages=10)
    memory.add("a", "user", "x")
    memory.clear("a")
    assert memory.get("a") == []
