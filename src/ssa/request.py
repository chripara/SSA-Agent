"""
>>> STORY-GUIDE  US-SSA-E02-S01 - JSON input contract
Purpose:       turn a request file into a validated, normalized Request, or raise SsaError with the SRS-A §10 code.
Build:         Request dataclass; load_request(path) -> Request; parse_request(raw: str) -> Request.
Contract:      Request(schema_version: str, job_id: str, text: str, language: str, seed: int | None), frozen.
               parse_request: invalid JSON -> SSA_INVALID_JSON; text missing-or-empty-or-whitespace-only -> SSA_EMPTY_SCRIPT
               (checked before the generic schema result, A-3); any other schema violation (missing field, extra field,
               wrong request_type, schema_version pattern, job_id length or charset, language not "en") -> SSA_INVALID_JSON
               with the JSON Pointer of the first error. Text is normalized with text.normalize_text before it is stored.
Pattern:       schema file is the single source of field rules; this module only maps results to codes.
Collaborates:  schemas/request.schema.json, text.py, errors.py; called by cli.py.
Tests:         tests/test_request.py.
Assumptions:   A-1 (SRS-A), A-3, A-4 (script_document is an object); options live under input (§7.1).
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E01-S02 - English only
Purpose:       reject text that is not English after validation.
Build:         call language.is_english(text) and raise SsaError with the agreed code (Q-7).
Collaborates:  language.py.
Tests:         tests/test_language.py.
Assumptions:   Q-7.
<<< STORY-GUIDE
"""
