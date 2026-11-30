"""Chat session: keeps the conversation history and asks the model.

A chat is just a list of messages — `{"role": "user", ...}` and
`{"role": "assistant", ...}` — sent to Ollama on every turn, so the
model can see what was said before. The session owns that list; the
CLI and the API both use it, so the history logic lives in one place.
"""

from __future__ import annotations

from pydantic import BaseModel

from .ollama import OllamaChatResult, OllamaClient


class ChatResponse(BaseModel):
    """What one turn of chat returns (to the CLI, the API, or a test)."""

    model: str
    text: str
    latency_ms: float
    tokens_per_sec: float | None = None


class ChatSession:
    """One conversation with one model, via any OllamaClient."""

    def __init__(
        self,
        client: OllamaClient,
        model: str,
        history: list[dict[str, str]] | None = None,
    ) -> None:
        self.client = client
        self.model = model
        # Copy the history so the caller's list is never mutated.
        self.history: list[dict[str, str]] = list(history or [])

    def ask(self, message: str) -> ChatResponse:
        """Send a message, remember both sides, return the reply."""
        self.history.append({"role": "user", "content": message})
        result: OllamaChatResult = self.client.chat(self.model, self.history)
        self.history.append({"role": "assistant", "content": result.text})
        return ChatResponse(
            model=result.model,
            text=result.text,
            latency_ms=result.latency_ms,
            tokens_per_sec=result.tokens_per_sec,
        )

    def clear(self) -> None:
        """Forget the conversation so far."""
        self.history = []
