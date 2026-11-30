"""Config: the three small models, and 7B/8B staying out."""

from offline_assistant.config import MODEL_NAMES, MODELS, get_model, is_known_model


def test_three_models_for_8gb_ram():
    assert MODEL_NAMES == ["llama3.2:1b", "gemma2:2b", "qwen2.5:3b"]
    assert len(MODELS) == 3


def test_no_big_model_in_list():
    # A 7B/8B model would be too big/slow for 8 GB RAM — it must
    # never slip into the list by accident.
    for model in MODELS:
        assert model.params_b <= 3.0
        assert model.size_gb <= 2.0


def test_get_model_and_unknown_model():
    assert get_model("qwen2.5:3b").params_b == 3.0
    assert is_known_model("llama3.2:1b") is True
    assert is_known_model("llama3.1:8b") is False
    try:
        get_model("llama3.1:8b")
    except ValueError as exc:
        assert "llama3.1:8b" in str(exc)
    else:  # pragma: no cover - get_model must raise
        raise AssertionError("get_model did not raise for an unknown model")
