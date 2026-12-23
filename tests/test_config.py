"""Tests for deployment settings (US-SSA-E01-S03)."""

import pytest

from ssa import errors
from ssa.config import DEFAULT_OLLAMA_URL, load_settings
from ssa.errors import SsaError


def test_defaults_point_to_local_ollama(monkeypatch):
    monkeypatch.setenv("SSA_MODEL_ID", "qwen3:8b")
    for name in ("SSA_OLLAMA_URL", "SSA_LLM_TIMEOUT_S"):
        monkeypatch.delenv(name, raising=False)
    settings = load_settings()
    assert (settings.model_id, settings.ollama_url, settings.timeout_s) == (
        "qwen3:8b",
        DEFAULT_OLLAMA_URL,
        300.0,
    )


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:11434",
        "http://localhost:11500/",
        "http://[::1]:11434",
        "http://127.0.0.2:8080",
    ],
)
def test_accepts_loopback_urls(monkeypatch, url):
    monkeypatch.setenv("SSA_MODEL_ID", "m")
    monkeypatch.setenv("SSA_OLLAMA_URL", url)
    assert load_settings().ollama_url == url.rstrip("/")


@pytest.mark.parametrize(
    "url",
    [
        "http://192.168.1.20:11434",
        "http://ollama.example.com",
        "https://api.example.com/v1",
        "http://0.0.0.0:11434",
        "ftp://127.0.0.1",
    ],
)
def test_rejects_non_loopback_urls(monkeypatch, url):
    monkeypatch.setenv("SSA_MODEL_ID", "m")
    monkeypatch.setenv("SSA_OLLAMA_URL", url)
    with pytest.raises(SsaError) as info:
        load_settings()
    assert info.value.code == errors.REMOTE_LLM_NOT_ALLOWED


def test_requires_model_id(monkeypatch):
    monkeypatch.delenv("SSA_MODEL_ID", raising=False)
    with pytest.raises(SsaError) as info:
        load_settings()
    assert info.value.code == errors.MODEL_NOT_CONFIGURED


@pytest.mark.parametrize("value", ["abc", "0", "-5"])
def test_rejects_invalid_timeout(monkeypatch, value):
    monkeypatch.setenv("SSA_MODEL_ID", "m")
    monkeypatch.setenv("SSA_LLM_TIMEOUT_S", value)
    with pytest.raises(SsaError) as info:
        load_settings()
    assert info.value.code == errors.INVALID_CONFIG


def test_samples_default_to_one(monkeypatch):
    monkeypatch.setenv("SSA_MODEL_ID", "m")
    monkeypatch.delenv("SSA_SAMPLES", raising=False)
    assert load_settings().samples == 1


@pytest.mark.parametrize("value, samples", [("3", 3), ("9", 9)])
def test_accepts_odd_sample_counts(monkeypatch, value, samples):
    monkeypatch.setenv("SSA_MODEL_ID", "m")
    monkeypatch.setenv("SSA_SAMPLES", value)
    assert load_settings().samples == samples


@pytest.mark.parametrize("value", ["0", "2", "11", "x", "-1"])
def test_rejects_invalid_sample_counts(monkeypatch, value):
    """A vote needs an odd count, so a tie cannot happen; at most 9 to bound the run time."""
    monkeypatch.setenv("SSA_MODEL_ID", "m")
    monkeypatch.setenv("SSA_SAMPLES", value)
    with pytest.raises(SsaError) as info:
        load_settings()
    assert info.value.code == errors.INVALID_CONFIG
