"""
>>> STORY-GUIDE  US-SSA-E03-S01 - Variable scene count
Purpose:       group sentences into contiguous scenes covering the whole text, no cap.
Build:         segment(sentences, model, seed) -> list[SceneDraft].
Contract:      SceneDraft(order, sentences, location, characters, actions); every sentence in exactly one scene.
Pattern:       plain module functions (architecture.md).
Collaborates:  text.py, llm.py
Tests:         tests/test_segment.py
Assumptions:   Q-8
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E03-S02 - Scenery-based boundaries
Purpose:       start a scene on location, character-set or action-context change (SRS-A §8.1-8.3).
Build:         boundary rule with deterministic tie-break.
Contract:      -
Pattern:       plain module functions (architecture.md).
Collaborates:  llm.py
Tests:         tests/test_segment.py::test_golden_boundaries
Assumptions:   Q-9
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E02-S02 - Long scripts supported
Purpose:       deterministic internal chunking when the text exceeds the model context.
Build:         chunk and merge with fixed boundaries.
Contract:      -
Pattern:       plain module functions (architecture.md).
Collaborates:  llm.py
Tests:         tests/test_long_scripts.py
Assumptions:   Q-6
<<< STORY-GUIDE
"""


def segment(sentences, model, seed):
    raise NotImplementedError("US-SSA-E03-S01")
