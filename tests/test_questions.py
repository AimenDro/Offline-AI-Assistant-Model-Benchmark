"""The benchmark question set: 30 questions, valid shape, no gaps."""

from pathlib import Path

from offline_assistant.benchmark import CATEGORIES, load_questions

QUESTIONS_PATH = Path(__file__).resolve().parent.parent / "benchmark" / "questions.json"


def test_30_questions_unique_ids():
    questions = load_questions(QUESTIONS_PATH)
    assert len(questions) == 30
    ids = [q.id for q in questions]
    assert len(set(ids)) == 30


def test_six_questions_per_category():
    questions = load_questions(QUESTIONS_PATH)
    for category in CATEGORIES:
        assert sum(1 for q in questions if q.category == category) == 6


def test_each_question_has_2_to_5_lowercase_keywords():
    questions = load_questions(QUESTIONS_PATH)
    for q in questions:
        assert q.question.strip()
        assert 2 <= len(q.expected_keywords) <= 5
        for keyword in q.expected_keywords:
            assert keyword, q.id
            assert keyword == keyword.lower(), q.id
