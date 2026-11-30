"""Ollama layer: the real HTTP client and an offline fake client.

Ollama runs on your own machine and serves a small HTTP API on
http://localhost:11434. We talk to it with only the standard library
(`urllib`) — no extra HTTP dependency — through one endpoint:

    POST /api/chat   {"model": ..., "messages": [...], "stream": false}

Everything else in the codebase talks to an `OllamaClient`, never to
`urllib` directly, so tests and the benchmark can swap in the fake:

- `RealOllamaClient` — talks to a running Ollama server.
- `FakeOllamaClient` — deterministic, no server, no network. It knows
  the benchmark questions and answers the ones in its "correct" set
  with an answer that contains the expected keywords, and the rest
  with a plain "I am not sure". Each model gets a different correct
  set, so the stub benchmark shows different accuracies per model —
  a fake that scored 100% for every model would prove nothing.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Protocol

from pydantic import BaseModel

from .config import OLLAMA_HOST


class OllamaError(RuntimeError):
    """The Ollama call itself failed (not running, model not pulled).

    Raised instead of the raw urllib exception, so the CLI and API can
    print one clean line instead of a traceback.
    """


class OllamaChatResult(BaseModel):
    """One chat reply, plus the timing Ollama reported (if any)."""

    model: str
    text: str
    latency_ms: float
    tokens_per_sec: float | None = None
    eval_count: int | None = None
    eval_duration_ns: int | None = None


class OllamaClient(Protocol):
    def chat(
        self, model: str, messages: list[dict[str, str]]
    ) -> OllamaChatResult:
        ...


def _tokens_per_sec(
    eval_count: int | None, eval_duration_ns: int | None
) -> float | None:
    """Tokens per second from Ollama's eval stats, or None if missing."""
    if not eval_count or not eval_duration_ns:
        return None
    seconds = eval_duration_ns / 1_000_000_000
    if seconds <= 0:
        return None
    return eval_count / seconds


class RealOllamaClient:
    """Talks to a real Ollama server over HTTP (stdlib urllib only)."""

    def __init__(self, host: str | None = None, timeout: float = 120.0):
        self.host = (host or os.environ.get("OLLAMA_HOST") or OLLAMA_HOST).rstrip("/")
        self.timeout = timeout

    def chat(
        self, model: str, messages: list[dict[str, str]]
    ) -> OllamaChatResult:
        payload = json.dumps(
            {"model": model, "messages": messages, "stream": False}
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{self.host}/api/chat",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        started = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise OllamaError(
                "Ollama is not running — start it, then run "
                f"'ollama pull {model}'. "
                f"(Tried {self.host}; detail: {exc.reason})"
            ) from exc
        except urllib.error.HTTPError as exc:
            try:
                detail = exc.read().decode("utf-8")
            except Exception:  # noqa: BLE001 - best-effort detail
                detail = ""
            raise OllamaError(
                f"Ollama returned HTTP {exc.code} for model {model}: "
                f"{detail or exc.reason}. "
                f"If the model is not downloaded, run 'ollama pull {model}'."
            ) from exc
        latency_ms = (time.monotonic() - started) * 1000
        message = data.get("message") or {}
        text = message.get("content", "")
        eval_count = data.get("eval_count")
        eval_duration = data.get("eval_duration")
        return OllamaChatResult(
            model=data.get("model", model),
            text=text,
            latency_ms=latency_ms,
            tokens_per_sec=_tokens_per_sec(eval_count, eval_duration),
            eval_count=eval_count,
            eval_duration_ns=eval_duration,
        )


def _normalise(text: str) -> str:
    """Lowercase, strip punctuation/extra spaces — for matching questions."""
    return " ".join(
        "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in text.lower()).split()
    )


class FakeOllamaClient:
    """Deterministic offline stand-in for Ollama.

    `questions` is a list of dicts (or BenchmarkQuestion objects) with
    `id`, `question` and `expected_keywords`. `correct_by_model` maps a
    model name to the set of question ids that model "gets right".
    A correct answer is built from the question's own keywords, so it
    scores 1 under keyword scoring; a wrong answer is a plain
    "I am not sure", which scores 0. Questions the stub does not know
    get a generic stub reply.

    The fake also reports fixed, per-model timing so the stub
    benchmark shows the expected shape — the 1b model fastest, the
    3b model slowest — instead of ~0 ms for every model.
    """

    # Simulated speed per model: (latency_ms, tokens_per_sec).
    _FAKE_SPEED: dict[str, tuple[float, float]] = {
        "llama3.2:1b": (400.0, 40.0),
        "gemma2:2b": (700.0, 20.0),
        "qwen2.5:3b": (1100.0, 13.0),
    }

    def __init__(
        self,
        questions: list | None = None,
        correct_by_model: dict[str, set[str]] | None = None,
    ) -> None:
        self._by_text: dict[str, dict] = {}
        for q in questions or []:
            if isinstance(q, dict):
                item = q
            else:  # a BenchmarkQuestion — read its fields
                item = {
                    "id": q.id,
                    "question": q.question,
                    "expected_keywords": q.expected_keywords,
                }
            self._by_text[_normalise(item["question"])] = item
        self._correct_by_model = correct_by_model or {}

    def chat(
        self, model: str, messages: list[dict[str, str]]
    ) -> OllamaChatResult:
        user_text = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                user_text = msg.get("content", "")
                break
        base_latency, tps = self._FAKE_SPEED.get(model, (500.0, 25.0))
        # Small deterministic variation per question, so averages are
        # not suspiciously identical for every question.
        latency_ms = base_latency + (len(user_text) % 7) * 10.0
        item = self._by_text.get(_normalise(user_text))
        if item is None:
            text = f"Stub reply to: {user_text}"
        else:
            correct_ids = self._correct_by_model.get(model)
            if correct_ids is None or item["id"] in correct_ids:
                keywords = ", ".join(item["expected_keywords"])
                text = f"The answer is: {keywords}."
            else:
                text = "I am not sure about that."
        return OllamaChatResult(
            model=model,
            text=text,
            latency_ms=latency_ms,
            tokens_per_sec=tps,
            eval_count=20,
            eval_duration_ns=int(20 / tps * 1_000_000_000),
        )
