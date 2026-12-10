"""
Tests for scene enrichment: clear prompts (US-SSA-E04-S01).

>>> STORY-GUIDE  US-SSA-E04-S02, US-SSA-E04-S03 - test stubs
Purpose:       one stub per criterion; the implementing story replaces the skip with the real test.
Tests:         test_camera_continuity, test_style_tags_sorted_non_empty
<<< STORY-GUIDE
"""

import pytest

from ssa import errors
from ssa.enrich import MIN_WORDS, max_words, refine_prompt
from ssa.errors import SsaError


def draft(
    prompt,
    location="harbor pier, dawn, exterior",
    characters=("Nadia",),
    actions=("coils a wet rope",),
):
    return {
        "prompt": prompt,
        "location": location,
        "characters": list(characters),
        "actions": list(actions),
        "source_text": "Nadia coils a wet rope on the deck of a small blue boat at dawn.",
    }


def words(text):
    return len(text.split())


@pytest.mark.parametrize("seconds", [2.0, 8.0, 30.0])
def test_prompt_length_bounds(seconds):
    """US-SSA-E04-S01 C1, I1: 10 to 60 words, upper bound by duration band (Q-10)."""
    long = (
        "Nadia coils a long wet rope on the deck of her small blue boat while fog drifts over the grey harbor water at dawn. "
        * 6
    )
    short = "Nadia works."
    for text in (long, short):
        prompt = refine_prompt(draft(text), seconds)
        assert MIN_WORDS <= words(prompt) <= max_words(seconds) <= 60


def test_duration_bands():
    assert [max_words(s) for s in (2.0, 4.999, 5.0, 14.9, 15.0, 120.0)] == [25, 25, 40, 40, 60, 60]


def test_no_repeated_descriptor():
    """I2: repeated clauses and doubled words are removed."""
    prompt = refine_prompt(
        draft("Nadia coils a wet wet rope, foggy harbor, foggy harbor, at dawn on the pier."), 10.0
    )
    assert "wet wet" not in prompt
    assert prompt.lower().count("foggy harbor") == 1


def test_subject_setting_and_action_are_present():
    """I3: names the character, the place and an action, even when the draft prompt does not."""
    prompt = refine_prompt(draft("A beautiful soft light over everything."), 10.0)
    assert "Nadia" in prompt
    assert "harbor pier" in prompt.lower()
    assert "coils" in prompt.lower()


def test_prompt_is_deterministic_and_ends_cleanly():
    first = refine_prompt(draft("Nadia coils rope on the pier at dawn"), 10.0)
    assert first == refine_prompt(draft("Nadia coils rope on the pier at dawn"), 10.0)
    assert first.endswith(".")


def test_no_prompt_possible_is_reported():
    with pytest.raises(SsaError) as info:
        refine_prompt(
            {"prompt": "", "location": "", "characters": [], "actions": [], "source_text": ""}, 5.0
        )
    assert info.value.code == errors.PROMPT_GENERATION_FAILED


@pytest.mark.skip(reason="US-SSA-E04-S02 not implemented")
def test_camera_continuity():
    """US-SSA-E04-S02 I2."""


@pytest.mark.skip(reason="US-SSA-E04-S03 not implemented")
def test_style_tags_sorted_non_empty():
    """US-SSA-E04-S03 I1."""
