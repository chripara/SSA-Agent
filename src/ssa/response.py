"""
Build and serialize analyzer responses (SRS-A §7.2 envelope, §11.4-§11.5).

US-SSA-E02-S01 added the failed response and the JSON serialization. US-SSA-E01-S01 adds the
succeeded response, which is checked against the response schema before it leaves this module
(NFR-005), so an invalid response is never printed.

The response contract lives in schemas/response.schema.json (US-SSA-E05-S01): envelope from SRS-A
§7.2, scene fields from the newer SRS §7, one JSON object per category for controlnet, lora and
keyframes, ranges that img-engine's GenerateRequest accepts. Failed responses built here validate
against it.
"""

import json
from pathlib import Path

from jsonschema import Draft202012Validator

from ssa import errors
from ssa.errors import SsaError

RESPONSE_SCHEMA_VERSION = "1.0.0"
_SCHEMA = json.loads(
    (Path(__file__).parent / "schemas" / "response.schema.json").read_text(encoding="utf-8")
)
_VALIDATOR = Draft202012Validator(_SCHEMA)


def build_failed(job_id: str, code: str, message: str) -> dict:
    """Return the failed response for an error.

    Does: builds the response envelope with status "failed"; no side effects.
    Takes: job_id (str, echoed from the request, "" when it could not be read); code (str, a
    constant of ssa.errors); message (str, human-readable detail).
    Returns: {"schema_version": RESPONSE_SCHEMA_VERSION, "job_id", "status": "failed",
    "error": {"code", "message"}}; no "output" key.
    """
    return {
        "schema_version": RESPONSE_SCHEMA_VERSION,
        "job_id": job_id,
        "status": "failed",
        "error": {"code": code, "message": message},
    }


def serialize(response: dict) -> str:
    """Return the response as one line of JSON text.

    Does: serializes with sorted keys, compact separators and non-ASCII characters kept as UTF-8,
    so the same response always gives the same text (formalized by US-SSA-E06-S02).
    Takes: response (dict of JSON values).
    Returns: str without a trailing newline.
    """
    return json.dumps(response, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def build_succeeded(request, scenes: list[dict], total: float) -> dict:
    """Return the succeeded response, checked against the response schema.

    Does: builds the envelope with status "succeeded" and validates it; no side effects.
    Takes: request (ssa.request.Request, for job_id); scenes (list of scene dicts in the schema's
    shape, in order); total (float, total_duration_s).
    Returns: {"schema_version", "job_id", "status": "succeeded", "output": {"total_duration_s",
    "scenes"}}; no "error" key.
    Fails with: SsaError SCHEMA_VALIDATION_FAILED, naming the first violation by JSON Pointer.
    """
    response = {
        "schema_version": RESPONSE_SCHEMA_VERSION,
        "job_id": request.job_id,
        "status": "succeeded",
        "output": {"total_duration_s": total, "scenes": scenes},
    }
    violations = sorted(
        _VALIDATOR.iter_errors(response), key=lambda e: list(map(str, e.absolute_path))
    )
    if violations:
        first = violations[0]
        pointer = "/" + "/".join(str(part) for part in first.absolute_path)
        raise SsaError(
            errors.SCHEMA_VALIDATION_FAILED,
            f"response breaks the schema at {pointer}: {first.message}",
            pointer,
        )
    return response
