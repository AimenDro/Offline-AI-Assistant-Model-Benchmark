"""Ollama clients: fake answers, and real-client error handling."""

import json
import urllib.error

import pytest

from offline_assistant.ollama import FakeOllamaClient, OllamaError, RealOllamaClient


def test_fake_client_generic_reply():
    client = FakeOllamaClient()
    result = client.chat("llama3.2:1b", [{"role": "user", "content": "hello"}])
    assert result.model == "llama3.2:1b"
    assert "hello" in result.text
    assert result.latency_ms > 0
    assert result.tokens_per_sec == 40.0  # 1b is the fastest fake


def test_fake_client_different_speed_per_model():
    client = FakeOllamaClient()
    slow = client.chat("qwen2.5:3b", [{"role": "user", "content": "hi"}])
    fast = client.chat("llama3.2:1b", [{"role": "user", "content": "hi"}])
    assert slow.latency_ms > fast.latency_ms
    assert slow.tokens_per_sec < fast.tokens_per_sec


def test_fake_client_correct_and_wrong_answers():
    questions = [
        {
            "id": "q1",
            "question": "What is the capital of France?",
            "expected_keywords": ["paris", "france"],
        }
    ]
    client = FakeOllamaClient(
        questions=questions,
        correct_by_model={"llama3.2:1b": {"q1"}, "qwen2.5:3b": set()},
    )
    good = client.chat(
        "llama3.2:1b", [{"role": "user", "content": "What is the capital of France?"}]
    )
    bad = client.chat(
        "qwen2.5:3b", [{"role": "user", "content": "What is the capital of France?"}]
    )
    assert "paris" in good.text.lower()
    assert "paris" not in bad.text.lower()


def test_real_client_raises_clean_error_when_ollama_down(monkeypatch):
    def _boom(*args, **kwargs):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr("urllib.request.urlopen", _boom)
    client = RealOllamaClient()
    with pytest.raises(OllamaError) as excinfo:
        client.chat("llama3.2:1b", [{"role": "user", "content": "hi"}])
    assert "Ollama is not running" in str(excinfo.value)
    assert "ollama pull llama3.2:1b" in str(excinfo.value)


class _FakeResponse:
    """Minimal stand-in for urlopen's response (context manager)."""

    def __init__(self, payload: dict):
        self._payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(self._payload).encode("utf-8")


def test_real_client_parses_reply_and_tokens_per_sec(monkeypatch):
    payload = {
        "model": "llama3.2:1b",
        "message": {"role": "assistant", "content": "Paris."},
        "eval_count": 20,
        "eval_duration": 1_000_000_000,
    }
    monkeypatch.setattr(
        "urllib.request.urlopen", lambda *a, **k: _FakeResponse(payload)
    )
    result = RealOllamaClient().chat(
        "llama3.2:1b", [{"role": "user", "content": "capital of France?"}]
    )
    assert result.text == "Paris."
    assert result.tokens_per_sec == pytest.approx(20.0)
    assert result.latency_ms >= 0
