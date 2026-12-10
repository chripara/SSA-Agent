>>> STORY-GUIDE  US-SSA-E02-S01 - JSON input contract
Purpose:       the normative request contract (SRS-A §7.1) plus the field rules of §7.3, as one JSON Schema file.
Build:         Draft 2020-12 schema replacing the empty `{}` stub.
Contract:      required schema_version (pattern ^1\.0\.\d+$), job_id (8-64, pattern ^[A-Za-z0-9_-]+$ from §7.3), request_type (const analyze_script), input.
               input: additionalProperties false; required script_document {text: string minLength 1}; options {determinism {seed: integer}, language enum ["en"]}.
               additionalProperties false at the top level and in input (§7.1).
Pattern:       schema file is the single source of field rules.
Collaborates:  request.py.
Tests:         tests/test_request.py.
Assumptions:   A-1, A-4. §7.1 leaves script_document and options open to extra keys; keep it so unless Q-1 says otherwise.
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E03-S03 - No manual overrides in v1
Purpose:       prove no field can set scene boundaries.
Tests:         tests/test_request.py::test_rejects_boundary_override_field.
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E01-S02 - English only
Purpose:       language enum stays ["en"]; detection lives in language.py.
<<< STORY-GUIDE
