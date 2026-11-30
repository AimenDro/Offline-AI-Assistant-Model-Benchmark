"""Interactive CLI: chat with a local Ollama model.

Usage (from the repo folder, in VS Code's terminal):

    .venv\\Scripts\\activate
    python cli.py                     # default model llama3.2:1b
    python cli.py --model qwen2.5:3b
    python cli.py --list-models

Type a message, get a reply. Type `exit` or `quit` to stop, `/clear`
to forget the conversation so far. If Ollama is not running, you get
one clean line telling you how to start it — not a traceback.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Make src/ importable when run as `python cli.py` from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from offline_assistant.chat import ChatSession  # noqa: E402
from offline_assistant.config import DEFAULT_MODEL, MODEL_NAMES, OLLAMA_HOST  # noqa: E402
from offline_assistant.ollama import OllamaError, RealOllamaClient  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Chat with a local Ollama model.")
    parser.add_argument(
        "--model", default=DEFAULT_MODEL, help="Ollama model to chat with"
    )
    parser.add_argument(
        "--list-models", action="store_true", help="List the supported models and exit"
    )
    parser.add_argument(
        "--host", default=OLLAMA_HOST, help="Ollama host (default: http://localhost:11434)"
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.list_models:
        print("Supported models (for 8 GB RAM):")
        for name in MODEL_NAMES:
            print(f"  - {name}")
        return 0
    if args.model not in MODEL_NAMES:
        print(
            f"Unknown model: {args.model!r}. Choose one of: {', '.join(MODEL_NAMES)}"
        )
        return 2

    print(f"Offline AI Assistant — model: {args.model} — Ollama: {args.host}")
    print("Type your message, or 'exit' to quit, '/clear' to start over.")
    session = ChatSession(RealOllamaClient(host=args.host), args.model)
    while True:
        try:
            message = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            return 0
        if not message:
            continue
        if message.lower() in ("exit", "quit"):
            print("Bye!")
            return 0
        if message == "/clear":
            session.clear()
            print("Conversation cleared.")
            continue
        try:
            reply = session.ask(message)
        except OllamaError as exc:
            print(f"Error: {exc}")
            continue
        tps = (
            f", {reply.tokens_per_sec:.1f} tokens/s"
            if reply.tokens_per_sec is not None
            else ""
        )
        print(f"Bot: {reply.text}")
        print(f"({reply.latency_ms:.0f} ms{tps})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
