"""
Adapter for the local model runtime (US-SSA-E01-S03): Ollama on the loopback interface.

Third-party runtime: Ollama (https://ollama.com), HTTP API POST /api/generate, tested with
Ollama 0.40.21 and mistral:latest (7.2B, Q4_K_M) on an RTX 5070 Ti. Only this module talks to it.

How a call works:
  1. Build one non-streaming request: model, prompt, format ("json" or a JSON Schema), and
     options temperature 0, top_k 1 and the given seed, so the same input gives the same output
     on the same machine and model (SRS-A §9; scope in ssa.determinism).
  2. Send it with a proxy-free opener: environment proxy variables are ignored, so the request
     never leaves the machine even when a proxy is configured.
  3. Parse the model's "response" text as JSON and return it.
Failures: runtime unreachable, timeout or invalid JSON -> MODEL_INFERENCE_FAILED; HTTP 404 from
the runtime (model not installed) -> MODEL_NOT_FOUND.

Context window: every call asks for CONTEXT_TOKENS (num_ctx) so a chunk of
ssa.segment.MAX_CHUNK_WORDS words, the instructions and the answer fit (US-SSA-E02-S02).

Determinism (US-SSA-E06-S02): before every real call the same request is sent with
num_predict PRIME_TOKENS and its answer ignored. Ollama keeps the evaluated prompt in its cache,
and an answer computed from the cache was seen to differ from a freshly computed one (first run
after a model load versus later runs). Priming makes every real answer come from the cached state,
so repeated runs match. Scope of the guarantee: ssa.determinism.

Sampling for the scene-start vote (ssa.segment, SSA_SAMPLES > 1): generate_json(..., sample=True)
replaces greedy decoding with bounded sampling (SAMPLE_TEMPERATURE, SAMPLE_TOP_K, SAMPLE_TOP_P).
The seed still fixes the sampler, so the same call repeats on the same machine and model.
"""

import json
import urllib.error
import urllib.request

from ssa import errors
from ssa.config import Settings
from ssa.errors import SsaError

_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


CONTEXT_TOKENS = 8192
PRIME_TOKENS = 1
SAMPLE_TEMPERATURE = 0.6
SAMPLE_TOP_K = 40
SAMPLE_TOP_P = 0.9


class LocalModel:
    """Local model runtime client; holds only the Settings, no connection state."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def generate_json(
        self, prompt: str, seed: int, schema: dict | None = None, sample: bool = False
    ) -> dict:
        """Ask the local model for a JSON answer.

        Does: one priming POST with the same request and num_predict PRIME_TOKENS (answer ignored),
        then the real POST to {ollama_url}/api/generate with deterministic decoding.
        Takes: prompt (str); seed (int, decoding seed); schema (dict or None, JSON Schema the answer
        must follow; None asks for any JSON object); sample (bool, bounded seeded sampling instead
        of greedy decoding).
        Returns: the parsed JSON answer (dict or list as the model produced it).
        Fails with: SsaError MODEL_NOT_FOUND (runtime answers 404), MODEL_INFERENCE_FAILED
        (unreachable, timeout, HTTP error, answer not JSON).
        """
        fmt = schema if schema is not None else "json"
        self._post(prompt, seed, fmt, PRIME_TOKENS, sample)
        payload = self._post(prompt, seed, fmt, None, sample)
        try:
            return json.loads(payload["response"])
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise SsaError(
                errors.MODEL_INFERENCE_FAILED, "local model did not return valid JSON"
            ) from exc

    def _post(self, prompt: str, seed: int, fmt, num_predict: int | None, sample: bool) -> dict:
        options = {"temperature": 0, "top_k": 1, "seed": seed, "num_ctx": CONTEXT_TOKENS}
        if sample:
            options.update(temperature=SAMPLE_TEMPERATURE, top_k=SAMPLE_TOP_K, top_p=SAMPLE_TOP_P)
        if num_predict is not None:
            options["num_predict"] = num_predict
        body = {
            "model": self.settings.model_id,
            "prompt": prompt,
            "stream": False,
            "format": fmt,
            "options": options,
        }
        url = f"{self.settings.ollama_url}/api/generate"
        request = urllib.request.Request(
            url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"}
        )
        try:
            with _OPENER.open(request, timeout=self.settings.timeout_s) as reply:
                return json.loads(reply.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                raise SsaError(
                    errors.MODEL_NOT_FOUND,
                    f"model {self.settings.model_id!r} is not installed in the local runtime",
                ) from exc
            raise SsaError(
                errors.MODEL_INFERENCE_FAILED, f"local runtime answered HTTP {exc.code}"
            ) from exc
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            raise SsaError(
                errors.MODEL_INFERENCE_FAILED,
                f"local runtime not reachable at {self.settings.ollama_url}: {exc}",
            ) from exc
