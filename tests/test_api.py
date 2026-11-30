"""FastAPI: health, models, chat — with the fake client injected."""

from fastapi.testclient import TestClient

import app as app_module
from offline_assistant.ollama import FakeOllamaClient


def _client():
    test_app = app_module.app
    test_app.dependency_overrides[app_module.get_client] = (
        lambda: FakeOllamaClient()
    )
    return TestClient(test_app)


def test_health():
    assert _client().get("/health").json() == {"status": "ok"}


def test_models_lists_three():
    data = _client().get("/models").json()
    names = [m["name"] for m in data["models"]]
    assert names == ["llama3.2:1b", "gemma2:2b", "qwen2.5:3b"]


def test_chat_returns_reply():
    resp = _client().post(
        "/chat", json={"model": "llama3.2:1b", "message": "hello"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["model"] == "llama3.2:1b"
    assert body["text"]
    assert body["latency_ms"] > 0


def test_chat_unknown_model_is_400():
    resp = _client().post("/chat", json={"model": "llama3.1:8b", "message": "hi"})
    assert resp.status_code == 400
