"""Configuration: which models we run, and why only small ones.

The laptop this project is built for has 8 GB of RAM. A language model
has to fit in RAM (plus room for Windows, VS Code and the browser) to
run at a usable speed. That is why we only use small models here:

- llama3.2:1b — about 1.3 GB download, fastest, weakest answers
- gemma2:2b — about 1.6 GB download, middle of the road
- qwen2.5:3b — about 1.9 GB download, slowest of the three, best answers

A 7B or 8B model (for example llama3.1:8b) is about 4.7 GB on disk and
needs far more RAM while it runs. On 8 GB it either crawls (a few
tokens per second) or fails to load at all once Windows and VS Code
are also running. That is not a guess — it is what the benchmark in
this repo is for: measure it, do not assume it. So 7B/8B models are
deliberately NOT in this list.
"""

from __future__ import annotations

import os

from pydantic import BaseModel

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
DEFAULT_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:1b")


class ModelInfo(BaseModel):
    """One Ollama model: its name, size, and what to expect from it."""

    name: str
    params_b: float
    size_gb: float
    notes: str


MODELS: list[ModelInfo] = [
    ModelInfo(
        name="llama3.2:1b",
        params_b=1.0,
        size_gb=1.3,
        notes="Smallest and fastest; weakest answers. Good first pull.",
    ),
    ModelInfo(
        name="gemma2:2b",
        params_b=2.0,
        size_gb=1.6,
        notes="Middle of the road: better answers than 1b, still quick.",
    ),
    ModelInfo(
        name="qwen2.5:3b",
        params_b=3.0,
        size_gb=1.9,
        notes="Largest of the three; slowest, usually the most accurate.",
    ),
]

MODEL_NAMES: list[str] = [m.name for m in MODELS]


def get_model(name: str) -> ModelInfo:
    """Return the ModelInfo for a model name, or raise ValueError."""
    for model in MODELS:
        if model.name == name:
            return model
    raise ValueError(
        f"Unknown model: {name!r}. Choose one of: {', '.join(MODEL_NAMES)}"
    )


def is_known_model(name: str) -> bool:
    """True if the name is one of the three supported models."""
    return name in MODEL_NAMES
