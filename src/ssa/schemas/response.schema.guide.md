>>> STORY-GUIDE  US-SSA-E05-S01 - Schema fields
Purpose:       the response contract (SRS-A §7.2) with every scene field shape defined.
Build:         Draft 2020-12 schema replacing the `{}` stub; status enum limited to succeeded|failed in v1 (A-2).
Contract:      fields per SRS-A §7.2; controlnet, lora, keyframes item shapes to define; optional source_span (Q-8).
Pattern:       schema file is the single source.
Collaborates:  response.py.
Tests:         tests/test_response.py.
Assumptions:   Q-1, Q-12.
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E01-S01 - Scene list + prompts
Purpose:       the succeeded response must validate against this schema before it is printed (NFR-005).
<<< STORY-GUIDE
