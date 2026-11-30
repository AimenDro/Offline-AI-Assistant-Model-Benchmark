"""Benchmark harness: ask every model the same questions, score them.

Scoring is keyword-based, on purpose. Small local models rarely
give the exact same wording as an answer key, so exact-match scoring
would mark good answers wrong. Instead each question lists 2-5
keywords that a correct short answer must contain (for example,
"paris" for the capital of France). An answer scores 1 if at least
one keyword appears in it (case-insensitive), otherwise 0.

That is a rough measure — it can be fooled by an answer that mentions
a keyword without really answering — but it is deterministic, cheap,
and good enough to compare three small models on the same 30
questions. The README says so; the number is a comparison, not a
claim that a model "knows" 86% of everything.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel

from .config import MODEL_NAMES
from .metrics import get_memory_mb
from .ollama import OllamaClient

CATEGORIES = [
    "general_knowledge",
    "maths",
    "coding",
    "reasoning",
    "summarisation",
]


class BenchmarkQuestion(BaseModel):
    """One benchmark question, with the keywords a correct answer has."""

    id: str
    category: str
    question: str
    expected_keywords: list[str]


class ModelBenchmarkResult(BaseModel):
    """One model's score over the whole question set."""

    model: str
    total: int
    correct: int
    accuracy: float
    avg_latency_ms: float
    avg_tokens_per_sec: float | None = None
    total_time_s: float
    ram_used_mb: float | None = None


def load_questions(path: str | Path) -> list[BenchmarkQuestion]:
    """Load benchmark/questions.json into BenchmarkQuestion objects."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [BenchmarkQuestion.model_validate(item) for item in data]


def score_answer(answer: str, expected_keywords: list[str]) -> int:
    """1 if any expected keyword appears in the answer, else 0."""
    lowered = answer.lower()
    for keyword in expected_keywords:
        if keyword.lower() in lowered:
            return 1
    return 0


def run_benchmark(
    client: OllamaClient,
    questions: list[BenchmarkQuestion],
    models: list[str] | None = None,
) -> list[ModelBenchmarkResult]:
    """Run every question against every model and score the answers."""
    results: list[ModelBenchmarkResult] = []
    for model in models or MODEL_NAMES:
        correct = 0
        latencies: list[float] = []
        speeds: list[float] = []
        for question in questions:
            result = client.chat(
                model, [{"role": "user", "content": question.question}]
            )
            correct += score_answer(result.text, question.expected_keywords)
            latencies.append(result.latency_ms)
            if result.tokens_per_sec is not None:
                speeds.append(result.tokens_per_sec)
        total = len(questions)
        results.append(
            ModelBenchmarkResult(
                model=model,
                total=total,
                correct=correct,
                accuracy=correct / total if total else 0.0,
                avg_latency_ms=sum(latencies) / len(latencies) if latencies else 0.0,
                avg_tokens_per_sec=sum(speeds) / len(speeds) if speeds else None,
                total_time_s=sum(latencies) / 1000,
                ram_used_mb=get_memory_mb(),
            )
        )
    return results


def results_table(results: list[ModelBenchmarkResult]) -> str:
    """The results as a Markdown table (used in results/*.md + README)."""
    lines = [
        "| Model | Correct | Accuracy | Avg latency | Avg tokens/s |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        tps = f"{r.avg_tokens_per_sec:.1f}" if r.avg_tokens_per_sec is not None else "—"
        lines.append(
            f"| {r.model} | {r.correct}/{r.total} | {r.accuracy:.1%} | "
            f"{r.avg_latency_ms:.0f} ms | {tps} |"
        )
    return "\n".join(lines)


def write_results(
    results: list[ModelBenchmarkResult], json_path: str | Path, md_path: str | Path
) -> None:
    """Write results as JSON (full data) and Markdown (readable table)."""
    json_path = Path(json_path)
    md_path = Path(md_path)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps([r.model_dump() for r in results], indent=2),
        encoding="utf-8",
    )
    md_path.write_text(
        "# Benchmark results\n\n" + results_table(results) + "\n",
        encoding="utf-8",
    )
