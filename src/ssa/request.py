"""
>>> STORY-GUIDE  US-SSA-E02-S01 - JSON input contract
Purpose:       turn a request file into a validated, normalized Request, or raise SsaError with the SRS-A §10 code.
Build:         Request dataclass; load_request(path) -> Request; parse_request(raw: str) -> Request.
Contract:      Request(schema_version: str, job_id: str, text: str, language: str, seed: int | None), frozen.
               parse_request: one code per case (errors.py, docs/error-codes.md): invalid JSON; empty-or-whitespace-only text
               (checked before the generic schema result, A-3); missing field; unknown field; schema_version pattern;
               request_type; job_id length or charset; language not "en"; any other violation -> INVALID_INPUT.
               The message names the JSON Pointer of the field. One error is reported, chosen by a fixed order. Text is normalized with text.normalize_text before it is stored.
Pattern:       schema file is the single source of field rules; this module only maps results to codes.
Collaborates:  schemas/request.schema.json, text.py, errors.py; called by cli.py.
Tests:         tests/test_request.py.
Assumptions:   A-1 (SRS-A schema, newer SRS codes), A-3, A-4 (script_document is an object); options live under input (§7.1).
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E01-S02 - English only
Purpose:       reject text that is not English after validation.
Build:         call language.is_english(text) and raise SsaError with the agreed code (Q-7).
Collaborates:  language.py.
Tests:         tests/test_language.py.
Assumptions:   Q-7.
<<< STORY-GUIDE
"""
