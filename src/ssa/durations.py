"""
>>> STORY-GUIDE  US-SSA-E05-S02 - Durations
Purpose:       positive per-scene durations proportional to text length, summing to the total (SRS-A §8.4).
Build:         durations(scene_word_counts) -> tuple[list[float], float].
Contract:      rate and D_MIN constants; sum within 1e-6; SSA_DURATION_RECONCILE_FAILED.
Pattern:       plain module functions (architecture.md).
Collaborates:  pipeline.py
Tests:         tests/test_durations.py
Assumptions:   Q-13
<<< STORY-GUIDE
"""


def durations(scene_word_counts):
    raise NotImplementedError("US-SSA-E05-S02")
