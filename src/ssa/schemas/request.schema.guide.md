No field can set or edit scene boundaries: every object in the schema has additionalProperties false, so such a field is rejected with UNKNOWN_FIELD (US-SSA-E03-S03, tests/test_request.py::test_rejects_boundary_override_field).

The `language` enum stays ["en"] (UNSUPPORTED_LANGUAGE); detection of non-English text lives in src/ssa/language.py (NON_ENGLISH_TEXT, US-SSA-E01-S02).

`input.options.style_tags` (US-SSA-E04-S03, Q-11) is optional: at most 20 unique lowercase tags of 1-40 characters (`a-z 0-9`, space, `-`); any violation is INVALID_STYLE_TAGS. The tags are added to every scene's `style_cues`.
