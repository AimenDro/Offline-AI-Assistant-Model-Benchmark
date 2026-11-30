"""Benchmark runner: the same 30 questions, every model, scored.

Usage (from the repo folder, in VS Code's terminal):

    .venv\\Scripts\\activate
    python eval/run_benchmark.py --stub     # no Ollama needed
    python eval/run_benchmark.py            # real Ollama models
    python eval/run_benchmark.py --models llama3.2:1b qwen2.5:3b

Results go to results/benchmark_results.json and
results/benchmark_results.md.

--stub uses FakeOllamaClient with a different "correct" set per
model, on purpose: llama3.2:1b gets 18/30 right, gemma2:2b gets
22/30, qwen2.5:3b gets 26/30. The stub numbers are NOT real model
results — they only prove the harness runs and scores. Real numbers
come from running without --stub on a machine with Ollama and the
models pulled. Real mode fails cleanly if Ollama is not running.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Make src/ importable when run as `python eval/run_benchmark.py`.
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from offline_assistant.benchmark import (  # noqa: E402
    load_questions,
    results_table,
    run_benchmark,
    write_results,
)
from offline_assistant.config import MODEL_NAMES  # noqa: E402
from offline_assistant.ollama import FakeOllamaClient, OllamaError, RealOllamaClient  # noqa: E402

# Stub "correct" sets, by question index (0-29, in questions.json order).
# Spread across categories so no model is perfect in one category only.
def _build_stub_correct(ids: list[str]) -> dict[str, set[str]]:
    return {
        # 18/30 (60.0%): wrong on every 4th and 5th question in each 5.
        "llama3.2:1b": {qid for i, qid in enumerate(ids) if i % 5 in (0, 1, 2)},
        # 22/30 (73.3%): wrong on 8 spread-out questions.
        "gemma2:2b": {
            qid for i, qid in enumerate(ids) if i not in (3, 7, 11, 15, 19, 23, 27, 29)
        },
        # 26/30 (86.7%): wrong on only 4 questions.
        "qwen2.5:3b": {
            qid for i, qid in enumerate(ids) if i not in (4, 14, 24, 29)
        },
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the model benchmark.")
    parser.add_argument(
        "--stub", action="store_true", help="Use the fake client (no Ollama needed)"
    )
    parser.add_argument(
        "--models", nargs="+", default=None, help="Models to test (default: all three)"
    )
    parser.add_argument(
        "--questions",
        default=str(ROOT / "benchmark" / "questions.json"),
        help="Path to questions.json",
    )
    parser.add_argument(
        "--output",
        default=str(ROOT / "results" / "benchmark_results.json"),
        help="Where to write the JSON results",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    models = args.models or MODEL_NAMES
    unknown = [m for m in models if m not in MODEL_NAMES]
    if unknown:
        print(f"Unknown model(s): {', '.join(unknown)}. Choose from: {', '.join(MODEL_NAMES)}")
        return 2
    questions = load_questions(args.questions)
    print(f"Loaded {len(questions)} questions.")
    if args.stub:
        correct = _build_stub_correct([q.id for q in questions])
        client = FakeOllamaClient(questions=questions, correct_by_model=correct)
        print("Mode: STUB (fake client — results are not real model results)")
    else:
        client = RealOllamaClient()
        print("Mode: REAL Ollama (make sure Ollama is running and models are pulled)")
    try:
        results = run_benchmark(client, questions, models=models)
    except OllamaError as exc:
        print(f"Error: {exc}")
        return 1
    json_path = Path(args.output)
    md_path = json_path.with_suffix(".md")
    write_results(results, json_path, md_path)
    print()
    print(results_table(results))
    print()
    print(f"Wrote {json_path}")
    print(f"Wrote {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
