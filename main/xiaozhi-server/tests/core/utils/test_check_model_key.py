"""Behavioral tests for check_model_key."""
import pytest

from core.utils.util import check_model_key


@pytest.mark.parametrize("model_key", [None, ""])
def test_missing_key_reports_error_instead_of_crashing(model_key):
    """A missing key returns a useful error rather than raising TypeError."""
    msg = check_model_key("LLM", model_key)
    assert msg is not None
    assert "API key" in msg
    assert "not set" in msg


@pytest.mark.parametrize("model_key", ["你的api_key", "your api_key", " Your API key"])
def test_placeholder_key_reports_error_with_current_value(model_key):
    """Chinese and English placeholder keys are reported with their current value."""
    msg = check_model_key("LLM", model_key)
    assert msg is not None
    assert "API key" in msg
    assert "not set" in msg
    assert model_key.strip() in msg


def test_real_key_passes():
    """A real key should not be rejected."""
    assert check_model_key("LLM", "sk-abcdef123456") is None
    assert check_model_key("LLM", "client-your-secret-123") is None


def test_model_type_is_mentioned_in_the_message():
    """The error message identifies the module."""
    msg = check_model_key("VLLM", None)
    assert "VLLM" in msg
