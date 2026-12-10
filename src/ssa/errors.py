"""
>>> STORY-GUIDE  US-SSA-E02-S01 - JSON input contract
Purpose:       one exception type and the error codes (newer SRS §9 style, one code per validation case), so every module reports failures the same way.
Build:         SsaError(code, message, pointer); one constant per validation case (invalid JSON, missing field, unknown field,
               schema_version, request_type, job_id, empty script, language, other type errors) and docs/error-codes.md with the table.
Contract:      SsaError.code: str (a code constant from this module); .message: str (human-readable); .pointer: str | None (JSON Pointer of the field, e.g. "/job_id").
Pattern:       single exception type with a code; no class per code (architecture.md, Errors).
Collaborates:  raised by request.py; turned into a failed response by cli.py via response.py.
Tests:         tests/test_request.py (asserts codes).
Assumptions:   Q-1 answered (round 2): newer SRS codes, one per case.
<<< STORY-GUIDE

>>> STORY-GUIDE  later stories
Purpose:       each later story adds the code it raises, in the same style, and documents it in docs/error-codes.md:
               MODEL_NOT_FOUND / model failure (E01-S03), segmentation failure (E03-S01), duration reconcile (E05-S02),
               prompt failure (E04-S01), camera continuity (E04-S02), determinism config (E06-S02), style tag policy (E04-S03),
               SCHEMA_VALIDATION_FAILED for the response gate (E01-S01), INTERNAL_ERROR for unexpected failures.
Assumptions:   detected non-English code is open (Q-7).
<<< STORY-GUIDE
"""


class SsaError(Exception):
    """Failure with an SRS-A error code. Stub: fields are defined by US-SSA-E02-S01."""
