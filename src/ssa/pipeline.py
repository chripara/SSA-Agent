"""
>>> STORY-GUIDE  US-SSA-E01-S01 - Scene list + prompts
Purpose:       orchestrate one analysis: segment, enrich, durations, weights, seeds, response.
Build:         analyze(request) -> dict.
Contract:      analyze(request: Request) -> dict (succeeded response). Steps: split sentences, segment, enrich, durations, weights, seeds, build_succeeded.
Pattern:       plain module functions (architecture.md).
Collaborates:  segment.py, enrich.py, durations.py, weights.py, determinism.py, response.py
Tests:         tests/test_pipeline.py
Assumptions:   -
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E02-S03 - Single full pass
Purpose:       return succeeded only with the complete scene list; otherwise failed.
Build:         status rule and check that every sentence is covered.
Contract:      -
Pattern:       plain module functions (architecture.md).
Collaborates:  segment.py
Tests:         tests/test_pipeline.py::test_no_partial_success
Assumptions:   -
<<< STORY-GUIDE
"""


def analyze(request) -> dict:
    raise NotImplementedError("US-SSA-E01-S01")
