"""
>>> STORY-GUIDE  US-SSA-E02-S01 - JSON input contract
Purpose:       one exception type and the SRS-A §10 error codes, so every module reports failures the same way.
Build:         SsaError(code, message, pointer); constants SSA_INVALID_JSON and SSA_EMPTY_SCRIPT (the codes this story needs).
Contract:      SsaError.code: str (an SSA_* constant); .message: str (human-readable); .pointer: str | None (JSON Pointer of the field, e.g. "/job_id").
Pattern:       single exception type with a code; no class per code (architecture.md, Errors).
Collaborates:  raised by request.py; turned into a failed response by cli.py via response.py.
Tests:         tests/test_request.py (asserts codes).
Assumptions:   SRS-A codes are normative (Q-1).
<<< STORY-GUIDE

>>> STORY-GUIDE  later stories
Purpose:       each later story adds the §10 code it raises when it needs it:
               SSA_MODEL_INFERENCE_FAILED (E01-S03), SSA_SEGMENTATION_FAILED (E03-S01), SSA_DURATION_RECONCILE_FAILED (E05-S02),
               SSA_PROMPT_GENERATION_FAILED (E04-S01), SSA_CAMERA_CONTINUITY_FAILED (E04-S02),
               SSA_DETERMINISM_CONFIG_INVALID (E06-S02), SSA_STYLE_TAG_POLICY_VIOLATION (E04-S03).
Assumptions:   detected non-English code is open (Q-7).
<<< STORY-GUIDE
"""


class SsaError(Exception):
    """Failure with an SRS-A error code. Stub: fields are defined by US-SSA-E02-S01."""
