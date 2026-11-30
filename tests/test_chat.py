"""ChatSession: history is kept, and can be cleared."""

from offline_assistant.chat import ChatSession
from offline_assistant.ollama import FakeOllamaClient


def test_ask_returns_reply_and_keeps_history():
    session = ChatSession(FakeOllamaClient(), "llama3.2:1b")
    reply = session.ask("hello")
    assert reply.model == "llama3.2:1b"
    assert reply.text
    assert reply.latency_ms > 0
    # One user message + one assistant reply in the history.
    assert len(session.history) == 2
    assert session.history[0] == {"role": "user", "content": "hello"}
    assert session.history[1]["role"] == "assistant"


def test_second_turn_sees_first_turn():
    session = ChatSession(FakeOllamaClient(), "gemma2:2b")
    session.ask("first question")
    session.ask("second question")
    assert len(session.history) == 4


def test_clear_forgets_history():
    session = ChatSession(FakeOllamaClient(), "llama3.2:1b")
    session.ask("hello")
    session.clear()
    assert session.history == []


def test_history_passed_in_is_not_mutated():
    history = [{"role": "user", "content": "earlier"}]
    session = ChatSession(FakeOllamaClient(), "llama3.2:1b", history=history)
    session.ask("hello")
    assert history == [{"role": "user", "content": "earlier"}]
