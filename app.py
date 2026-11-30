"""FastAPI app: the same chat, over HTTP.

Run it (from the repo folder, in VS Code's terminal):

    .venv\\Scripts\\activate
    uvicorn app:app --reload

Then open http://127.0.0.1:8000/docs for the interactive docs.

Endpoints:
- GET  /health  — is the API up?
- GET  /models  — the three supported models
- POST /chat    — {"model": ..., "message": ..., "history": [...]}
                  Unknown model -> 400. Ollama not running -> 503
                  with one clean line, not a traceback.

The Ollama client is injected through `get_client()` so tests can
override it with FakeOllamaClient (see tests/test_api.py) — the app
itself never imports a fake.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Make src/ importable when run as `uvicorn app:app` from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from fastapi import Depends, FastAPI, HTTPException  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from offline_assistant.chat import ChatResponse, ChatSession  # noqa: E402
from offline_assistant.config import MODEL_NAMES, MODELS  # noqa: E402
from offline_assistant.ollama import OllamaClient, OllamaError, RealOllamaClient  # noqa: E402

app = FastAPI(title="Offline AI Assistant", version="0.1.0")


def get_client() -> OllamaClient:
    """The Ollama client for this request (overridable in tests)."""
    return RealOllamaClient()


class ChatRequest(BaseModel):
    """POST /chat body."""

    model: str = "llama3.2:1b"
    message: str
    history: list[dict[str, str]] = []


@app.get("/health")
def health() -> dict[str, str]:
    """Is the API up?"""
    return {"status": "ok"}


@app.get("/models")
def list_models() -> dict[str, list[dict]]:
    """The three supported models (for 8 GB RAM)."""
    return {"models": [m.model_dump() for m in MODELS]}


@app.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest, client: OllamaClient = Depends(get_client)
) -> ChatResponse:
    """Chat with one model. Unknown model -> 400."""
    if request.model not in MODEL_NAMES:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown model: {request.model!r}. "
            f"Choose one of: {', '.join(MODEL_NAMES)}",
        )
    session = ChatSession(client, request.model, history=request.history)
    try:
        return session.ask(request.message)
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
