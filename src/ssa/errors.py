"""
Error type and error codes of the Semantic Scene Analyzer.

Every failure is raised as SsaError with one code from this module; only cli.py turns it into a
failed response. Codes follow the newer SRS (§9) style, UPPER_SNAKE without prefix, with one code
per request validation case (user decision, Q-1). The table with causes and client actions is in
docs/error-codes.md; a new code is added here and there in the same commit.

>>> STORY-GUIDE  later stories
Purpose:       each later story adds the code it raises, in the same style, and documents it in docs/error-codes.md:
               style tag policy (E04-S03),
<<< STORY-GUIDE
"""

INVALID_JSON = "INVALID_JSON"
INVALID_INPUT = "INVALID_INPUT"
MISSING_FIELD = "MISSING_FIELD"
UNKNOWN_FIELD = "UNKNOWN_FIELD"
INVALID_SCHEMA_VERSION = "INVALID_SCHEMA_VERSION"
INVALID_REQUEST_TYPE = "INVALID_REQUEST_TYPE"
INVALID_JOB_ID = "INVALID_JOB_ID"
EMPTY_SCRIPT = "EMPTY_SCRIPT"
UNSUPPORTED_LANGUAGE = "UNSUPPORTED_LANGUAGE"
NON_ENGLISH_TEXT = "NON_ENGLISH_TEXT"
INTERNAL_ERROR = "INTERNAL_ERROR"
MODEL_NOT_CONFIGURED = "MODEL_NOT_CONFIGURED"
REMOTE_LLM_NOT_ALLOWED = "REMOTE_LLM_NOT_ALLOWED"
INVALID_CONFIG = "INVALID_CONFIG"
MODEL_NOT_FOUND = "MODEL_NOT_FOUND"
MODEL_INFERENCE_FAILED = "MODEL_INFERENCE_FAILED"
MODEL_OUTPUT_INVALID = "MODEL_OUTPUT_INVALID"
SCHEMA_VALIDATION_FAILED = "SCHEMA_VALIDATION_FAILED"
DETERMINISM_CONFIG_INVALID = "DETERMINISM_CONFIG_INVALID"
SEGMENTATION_FAILED = "SEGMENTATION_FAILED"
DURATION_RECONCILE_FAILED = "DURATION_RECONCILE_FAILED"
PROMPT_GENERATION_FAILED = "PROMPT_GENERATION_FAILED"
CAMERA_CONTINUITY_FAILED = "CAMERA_CONTINUITY_FAILED"


class SsaError(Exception):
    """Failure with an error code.

    Does: carries a machine-readable code, a human-readable message and the JSON Pointer of the
    field at fault, so the caller can build a failed response without parsing text.
    Takes: code (str, a constant of this module); message (str); pointer (str, RFC 6901 JSON
    Pointer, "" for the whole document).
    """

    def __init__(self, code: str, message: str, pointer: str = "") -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.pointer = pointer
