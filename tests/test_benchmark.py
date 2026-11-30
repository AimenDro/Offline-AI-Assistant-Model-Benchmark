"""Benchmark: keyword scoring, per-model results, file output."""

from offline_assistant.benchmark import (
    BenchmarkQuestion,
    load_questions,
    results_table,
    run_benchmark,
    score_answer,
    write_results,
)
from offline_assistant.ollama import FakeOllamaClient

QUESTIONS = [
    BenchmarkQuestion(
        id="q1",
        category="general_knowledge",
        question="What is the capital of France?",
        expected_keywords=["paris", "france"],
    ),
    BenchmarkQuestion(
        id="q2",
        category="maths",
        question="What is 7 multiplied by 8?",
        expected_keywords=["56", "eight"],
    ),
]


def test_score_answer_keyword_match_is_case_insensitive():
    assert score_answer("The capital is Paris.", ["paris"]) == 1
    assert score_answer("The capital is PARIS.", ["paris"]) == 1
    assert score_answer("The capital is London.", ["paris"]) == 0
    assert score_answer("I am not sure about that.", ["paris"]) == 0


def test_run_benchmark_different_accuracy_per_model():
    # One model gets both right, the other gets none right.
    client = FakeOllamaClient(
        questions=QUESTIONS,
        correct_by_model={
            "llama3.2:1b": {"q1", "q2"},
            "qwen2.5:3b": set(),
        },
    )
    results = run_benchmark(
        client, QUESTIONS, models=["llama3.2:1b", "qwen2.5:3b"]
    )
    by_model = {r.model: r for r in results}
    assert by_model["llama3.2:1b"].accuracy == 1.0
    assert by_model["qwen2.5:3b"].accuracy == 0.0
    assert by_model["llama3.2:1b"].total == 2
    # The 1b fake is faster than the 3b fake.
    assert (
        by_model["llama3.2:1b"].avg_latency_ms
        < by_model["qwen2.5:3b"].avg_latency_ms
    )


def test_write_results_creates_json_and_markdown(tmp_path):
    client = FakeOllamaClient(questions=QUESTIONS)
    results = run_benchmark(client, QUESTIONS, models=["llama3.2:1b"])
    write_results(results, tmp_path / "out.json", tmp_path / "out.md")
    assert (tmp_path / "out.json").exists()
    assert "llama3.2:1b" in (tmp_path / "out.md").read_text()
    assert "llama3.2:1b" in results_table(results)


def test_load_questions_from_repo_file():
    from pathlib import Path

    questions = load_questions(
        Path(__file__).resolve().parent.parent / "benchmark" / "questions.json"
    )
    assert len(questions) == 30
