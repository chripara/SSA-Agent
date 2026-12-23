"""
Deployment settings read from environment variables (US-SSA-E01-S03).

The analyzer talks only to a local model runtime (Ollama) on the loopback interface, so a
configured URL whose host is not loopback is refused before any connection is made.

Variables:
  SSA_MODEL_ID       Ollama model name, required (for example "mistral:latest").
  SSA_OLLAMA_URL     runtime base URL, default http://127.0.0.1:11434; host must be loopback.
  SSA_LLM_TIMEOUT_S  seconds to wait for one model call, default 300.
  SSA_SAMPLES        answers per chunk for the scene-start vote, odd, 1-9, default 1 (one greedy
                     call, no vote); see ssa.segment.

SSA_SEED_SECRET (seed derivation secret, SRS-A §9.1) is read by ssa.determinism only when a
request has no seed, so a missing secret never blocks requests that carry their own seed.
"""

import ipaddress
import os
from dataclasses import dataclass
from urllib.parse import urlsplit

from ssa import errors
from ssa.errors import SsaError

DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434"
DEFAULT_TIMEOUT_S = 300.0
MAX_SAMPLES = 9


@dataclass(frozen=True)
class Settings:
    """Model runtime settings: model name, loopback base URL without trailing slash, timeout in
    seconds, answers per chunk for the scene-start vote."""

    model_id: str
    ollama_url: str = DEFAULT_OLLAMA_URL
    timeout_s: float = DEFAULT_TIMEOUT_S
    samples: int = 1


def load_settings() -> Settings:
    """Read Settings from the environment.

    Returns: Settings.
    Fails with: SsaError MODEL_NOT_CONFIGURED when SSA_MODEL_ID is missing or empty;
    REMOTE_LLM_NOT_ALLOWED when SSA_OLLAMA_URL is not http(s) on a loopback host;
    INVALID_CONFIG when SSA_LLM_TIMEOUT_S is not a positive number or SSA_SAMPLES is not an odd
    whole number from 1 to MAX_SAMPLES.
    """
    model_id = os.environ.get("SSA_MODEL_ID", "").strip()
    if not model_id:
        raise SsaError(errors.MODEL_NOT_CONFIGURED, "SSA_MODEL_ID is not set")
    url = os.environ.get("SSA_OLLAMA_URL", DEFAULT_OLLAMA_URL).strip().rstrip("/")
    if not _is_loopback_url(url):
        raise SsaError(
            errors.REMOTE_LLM_NOT_ALLOWED,
            f"SSA_OLLAMA_URL must point to this machine (loopback), got {url}",
        )
    raw_timeout = os.environ.get("SSA_LLM_TIMEOUT_S", str(DEFAULT_TIMEOUT_S))
    try:
        timeout_s = float(raw_timeout)
    except ValueError:
        timeout_s = 0.0
    if timeout_s <= 0:
        raise SsaError(
            errors.INVALID_CONFIG,
            f"SSA_LLM_TIMEOUT_S must be a positive number, got {raw_timeout!r}",
        )
    raw_samples = os.environ.get("SSA_SAMPLES", "1").strip()
    samples = int(raw_samples) if raw_samples.isdigit() else 0
    if not (1 <= samples <= MAX_SAMPLES and samples % 2 == 1):
        raise SsaError(
            errors.INVALID_CONFIG,
            f"SSA_SAMPLES must be an odd whole number from 1 to {MAX_SAMPLES}, got {raw_samples!r}",
        )
    return Settings(model_id=model_id, ollama_url=url, timeout_s=timeout_s, samples=samples)


def _is_loopback_url(url: str) -> bool:
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return False
    if parts.hostname == "localhost":
        return True
    try:
        return ipaddress.ip_address(parts.hostname).is_loopback
    except ValueError:
        return False
