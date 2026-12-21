"""Tests for scene enrichment: clear prompts (US-SSA-E04-S01), camera direction (US-SSA-E04-S02), style tags (US-SSA-E04-S03)."""

import pytest

from ssa import errors, vocab
from ssa.enrich import (
    MIN_WORDS,
    check_camera,
    choose_camera,
    max_words,
    refine_prompt,
    style_tags,
)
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


def scene(location, characters=(), actions=(), prompt=""):
    return {
        "location": location,
        "characters": list(characters),
        "actions": list(actions),
        "prompt": prompt,
    }


def test_camera_cues_are_non_empty_vocabulary_strings():
    """US-SSA-E04-S02 C1, I1: three non-empty cues per scene, one from each fixed vocabulary."""
    scenes = [
        scene("harbor pier, dawn, exterior", ["Nadia"], ["coils a wet rope"]),
        scene("boat cabin, morning, interior", ["Nadia", "Tomas"], ["argue over a map"]),
        scene("", [], [], ""),
    ]
    cues = choose_camera(scenes)
    assert len(cues) == 3
    for shot, angle, motion in cues:
        assert shot in vocab.SHOT_SIZES and angle in vocab.ANGLES and motion in vocab.MOVES


def test_camera_priority_order():
    """US-SSA-E04-S02 I3: new location -> wide; else cue word; else cast size; angle and motion by cue words."""
    scenes = [
        scene("market square, noon, exterior", ["Ava"], ["a tear runs down her face"]),
        scene("market square, noon, exterior", ["Ava"], ["a tear runs down her face"]),
        scene("market square, noon, exterior", ["Ava", "Ben", "Cy"], ["the crowd watches"]),
        scene("rooftop, night, exterior", ["Ben"], ["looks down at the street"]),
        scene("rooftop, night, exterior", ["Ben"], ["runs to the edge"]),
        scene("rooftop, night, exterior", ["Ben"], ["stands still"]),
    ]
    cues = choose_camera(scenes)
    assert cues[0][0] == "wide shot"  # first scene at a location establishes it
    assert cues[1][0] == "medium shot"  # close-up word, but one step from wide (continuity)
    assert cues[2][0] == "wide shot"  # crowd word
    assert cues[3] == ["wide shot", "high angle", "static camera"]  # new location; looks down
    assert cues[4] == ["medium shot", "high angle", "tracking camera"]  # angle kept; runs
    assert cues[5] == ["medium shot", "high angle", "static camera"]


def test_camera_continuity():
    """US-SSA-E04-S02 I2: same location -> shot size moves at most one step and angle is kept."""
    scenes = [scene("hall, day, interior", ["Ann"], ["walks in"])] + [
        scene("hall, day, interior", ["Ann"], [action])
        for action in (
            "looks up at the ceiling",
            "close on her eyes",
            "her hand shakes",
            "the crowd cheers",
        )
    ]
    cues = choose_camera(scenes)
    order = list(vocab.SHOT_SIZES)
    for previous, current in zip(cues, cues[1:], strict=False):
        assert abs(order.index(current[0]) - order.index(previous[0])) <= 1
    assert cues[1][1] == "low angle" and cues[2][1] == "low angle"
    check_camera(scenes, cues)


def test_location_change_is_a_cut():
    """US-SSA-E04-S02 I2: a new location may jump straight to any shot size."""
    scenes = [
        scene("hall, day, interior", ["Ann"], ["close on her eyes"]),
        scene("hall, day, interior", ["Ann"], ["close on her eyes"]),
        scene("hall, day, interior", ["Ann"], ["close on her eyes"]),
        scene("street, night, exterior", ["Ann"], ["walks"]),
    ]
    cues = choose_camera(scenes)
    assert [c[0] for c in cues] == ["wide shot", "medium shot", "close-up", "wide shot"]


@pytest.mark.parametrize(
    "cues",
    [
        [
            ["wide shot", "eye-level angle", "static camera"],
            ["close-up", "eye-level angle", "static camera"],
        ],
        [
            ["wide shot", "eye-level angle", "static camera"],
            ["medium shot", "dutch angle", "static camera"],
        ],
        [
            ["wide shot", "eye-level angle", "static camera"],
            ["medium shot", "high angle", "static camera"],
        ],
        [["wide shot", "eye-level angle", "static camera"]],
    ],
)
def test_broken_continuity_fails(cues):
    """US-SSA-E04-S02 I4: a jump, an unknown cue, an unasked angle change or a missing scene -> CAMERA_CONTINUITY_FAILED."""
    scenes = [scene("hall, day, interior", ["Ann"], ["walks"])] * 2
    with pytest.raises(SsaError) as info:
        check_camera(scenes, cues)
    assert info.value.code == errors.CAMERA_CONTINUITY_FAILED


@pytest.mark.parametrize(
    "location, actions, expected",
    [
        ("", [], ["cinematic"]),
        (
            "harbor pier, dawn, exterior",
            ["fog rolls over the water"],
            ["cinematic", "dawn", "exterior", "fog"],
        ),
        (
            "boat cabin, morning, interior",
            ["rain hammers the roof"],
            ["cinematic", "day", "interior", "rain"],
        ),
        ("rooftop, night, exterior", ["snow falls"], ["cinematic", "exterior", "night", "snow"]),
        ("INT. KITCHEN - EVENING", [], ["cinematic", "dusk", "interior"]),
    ],
)
def test_style_tags_sorted_non_empty(location, actions, expected):
    """US-SSA-E04-S03 C1, I1, I2: >= 1 tag from the vocabulary, sorted by code point."""
    tags = style_tags(scene(location, [], actions), [])
    assert tags == expected == sorted(tags)
    assert set(tags) <= set(vocab.STYLE_TAGS)


def test_user_tags_are_merged_and_sorted():
    """US-SSA-E04-S03 I3 (Q-11): user tags are always kept, merged without duplicates, then sorted."""
    tags = style_tags(scene("rooftop, night, exterior"), ["noir", "night"])
    assert tags == sorted(set(tags))
    assert {"noir", "night", "cinematic", "exterior"} <= set(tags)
    assert tags.count("night") == 1


def test_lead_does_not_put_a_name_in_front_of_an_action_that_starts_with_another():
    """Fix (found in the ref-01 output): no 'Tomas Nadia coils ...'."""
    text = refine_prompt(
        draft(
            "An older fisherwoman coils rope at a foggy harbor.",
            characters=("Nadia", "Tomas"),
            actions=("Nadia coils a wet rope on her boat",),
        ),
        20.0,
    )
    assert text.startswith("Nadia coils a wet rope on her boat at the harbor pier.")
