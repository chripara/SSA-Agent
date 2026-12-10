"""
Determinism helpers (US-SSA-E06-S02, SRS-A §9.1 and §9.6).

Guarantee (Q-16): the same request gives byte-identical response JSON when the machine, the
model (SSA_MODEL_ID and its installed digest), the Ollama version, the prompt template version
and the settings are the same. Other machines or GPUs are not covered.

How it is achieved:
- Canonical JSON: keys sorted, separators "," and ":", UTF-8 kept, shortest float form, NaN and
  infinity refused. output_hash is SHA-256 of that text.
- Master seed: the request's determinism.seed (modulo 2^64), or HMAC-SHA256(SSA_SEED_SECRET,
  job_id) truncated to its first 8 bytes when the request has none. Without either the run stops
  with DETERMINISM_CONFIG_INVALID. The secret is never logged or echoed.
- Decoding: temperature 0, top_k 1, seed (ssa.llm), and a priming call with the same prompt
  before every real call, because an answer from Ollama's prompt cache can differ from a freshly
  computed one (PC evidence from US-SSA-E01-S01 and the US-SSA-E03-S02 check).
- Prompt templates carry a version (ssa.pipeline.TEMPLATE_VERSION) that is logged (SRS-A §9.5).
"""

import hashlib
import hmac
import json
import os

from ssa import errors
from ssa.errors import SsaError

SEED_SPACE_64 = 2**64
MIN_SECRET_LENGTH = 16


def canonical_json(obj) -> str:
    """Return the canonical JSON text of obj.

    Takes: obj (JSON values only).
    Returns: str with sorted keys, no insignificant spaces, non-ASCII kept.
    Fails with: ValueError for NaN or infinity.
    """
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def output_hash(obj) -> str:
    """Return the SHA-256 hex digest of canonical_json(obj) encoded as UTF-8."""
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def load_seed_secret() -> str:
    """Read SSA_SEED_SECRET from the environment.

    Returns: the secret (str, at least MIN_SECRET_LENGTH characters).
    Fails with: SsaError DETERMINISM_CONFIG_INVALID when it is missing or too short; the message
    never contains the value.
    """
    secret = os.environ.get("SSA_SEED_SECRET", "")
    if not secret:
        raise SsaError(
            errors.DETERMINISM_CONFIG_INVALID,
            "request has no determinism.seed and SSA_SEED_SECRET is not set",
        )
    if len(secret) < MIN_SECRET_LENGTH:
        raise SsaError(
            errors.DETERMINISM_CONFIG_INVALID,
            f"SSA_SEED_SECRET must be at least {MIN_SECRET_LENGTH} characters",
        )
    return secret


def master_seed(request_seed: int | None, job_id: str, secret: str | None) -> int:
    """Return the 64-bit master seed of a run (SRS-A §9.1).

    Takes: request_seed (int or None); job_id (str); secret (str or None, used only when
    request_seed is None).
    Returns: int in [0, 2^64).
    Fails with: SsaError DETERMINISM_CONFIG_INVALID when both request_seed and secret are None.
    """
    if request_seed is not None:
        return request_seed % SEED_SPACE_64
    if secret is None:
        raise SsaError(errors.DETERMINISM_CONFIG_INVALID, "no determinism.seed and no seed secret")
    digest = hmac.new(secret.encode("utf-8"), job_id.encode("utf-8"), hashlib.sha256).digest()
    return int.from_bytes(digest[:8], "big")
