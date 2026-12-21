"""
Build and serialize analyzer responses (SRS-A §7.2 envelope, §11.4-§11.5).

US-SSA-E02-S01 adds the failed response for rejected requests and the JSON serialization; the
succeeded response follows with US-SSA-E01-S01.

>>> STORY-GUIDE  US-SSA-E01-S01 - Scene list + prompts
Purpose:       build the succeeded response and validate it against the response schema before it is emitted (NFR-005).
Build:         build_succeeded(request, scenes, total) -> dict.
Contract:      validates against schemas/response.schema.json; raises SsaError(SCHEMA_VALIDATION_FAILED) if invalid.
Pattern:       plain module functions (architecture.md).
Collaborates:  schemas/response.schema.json, determinism.py; called by pipeline.py.
Tests:         tests/test_response.py::test_builds_valid_succeeded_response.
Assumptions:   -
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E05-S01 - Schema fields
Purpose:       complete the shape of every scene field in the response schema.
Build:         refine schemas/response.schema.json (controlnet, lora, keyframes item shapes; required/optional).
Contract:      -
Pattern:       plain module functions (architecture.md).
Collaborates:  schemas/response.schema.json
Tests:         tests/test_response.py::test_contract_against_img_stub
Assumptions:   Q-1, Q-12
<<< STORY-GUIDE
"""

import json

RESPONSE_SCHEMA_VERSION = "1.0.0"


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


def build_succeeded(request, scenes, total) -> dict:
    raise NotImplementedError("US-SSA-E01-S01")
