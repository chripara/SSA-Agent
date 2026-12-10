>>> STORY-GUIDE  US-SSA-E03-S03 - No manual overrides in v1
Purpose:       prove no field can set scene boundaries.
Tests:         tests/test_request.py::test_rejects_boundary_override_field.
<<< STORY-GUIDE

The `language` enum stays ["en"] (UNSUPPORTED_LANGUAGE); detection of non-English text lives in src/ssa/language.py (NON_ENGLISH_TEXT, US-SSA-E01-S02).
