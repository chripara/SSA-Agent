"""
Adapter for the local model runtime (US-SSA-E01-S03): Ollama on the loopback interface.

Third-party runtime: Ollama (https://ollama.com), HTTP API POST /api/generate, tested with
Ollama 0.40.21 and mistral:latest (7.2B, Q4_K_M) on an RTX 5070 Ti. Only this module talks to it.

How a call works:
  1. Build one non-streaming request: model, prompt, format ("json" or a JSON Schema), and
     options temperature 0, top_k 1 and the given seed, so the same input gives the same output
     on the same machine and model (SRS-A §9; scope of the guarantee is US-SSA-E06-S02).
  2. Send it with a proxy-free opener: environment proxy variables are ignored, so the request
     never leaves the machine even when a proxy is configured.
  3. Parse the model's "response" text as JSON and return it.
Failures: runtime unreachable, timeout or invalid JSON -> MODEL_INFERENCE_FAILED; HTTP 404 from
the runtime (model not installed) -> MODEL_NOT_FOUND.

>>> STORY-GUIDE  US-SSA-E06-S02 - Determinism
Purpose:       fixed decoding settings and template_version.
Build:         pin temperature 0, seed, template_version constant.
Contract:      -
Pattern:       plain module functions (architecture.md).
Collaborates:  determinism.py
Tests:         tests/test_determinism.py
Assumptions:   Q-16
<<< STORY-GUIDE
"""

import json
import urllib.error
import urllib.request

from ssa import errors
from ssa.config import Settings
from ssa.errors import SsaError

_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class LocalModel:
    """Local model runtime client; holds only the Settings, no connection state."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def generate_json(self, prompt: str, seed: int, schema: dict | None = None) -> dict:
        """Ask the local model for a JSON answer.

        Does: one POST to {ollama_url}/api/generate with deterministic decoding; no other side effects.
        Takes: prompt (str); seed (int, decoding seed); schema (dict or None, JSON Schema the answer
        must follow; None asks for any JSON object).
        Returns: the parsed JSON answer (dict or list as the model produced it).
        Fails with: SsaError MODEL_NOT_FOUND (runtime answers 404), MODEL_INFERENCE_FAILED
        (unreachable, timeout, HTTP error, answer not JSON).
        """
        body = {
            "model": self.settings.model_id,
            "prompt": prompt,
            "stream": False,
            "format": schema if schema is not None else "json",
            "options": {"temperature": 0, "top_k": 1, "seed": seed},
        }
        url = f"{self.settings.ollama_url}/api/generate"
        request = urllib.request.Request(
            url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"}
        )
        try:
            with _OPENER.open(request, timeout=self.settings.timeout_s) as reply:
                payload = json.loads(reply.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                raise SsaError(
                    errors.MODEL_NOT_FOUND,
                    f"model {self.settings.model_id!r} is not installed in the local runtime",
                ) from exc
            raise SsaError(
                errors.MODEL_INFERENCE_FAILED, f"local runtime answered HTTP {exc.code}"
            ) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise SsaError(
                errors.MODEL_INFERENCE_FAILED,
                f"local runtime not reachable at {self.settings.ollama_url}: {exc}",
            ) from exc
        try:
            return json.loads(payload["response"])
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise SsaError(
                errors.MODEL_INFERENCE_FAILED, "local model did not return valid JSON"
            ) from exc
