"""Tests for segmentation (US-SSA-E03-S01) with a fake model.

>>> STORY-GUIDE  US-SSA-E03-S02 - test stubs
Purpose:       one stub per criterion; the implementing story replaces the skip with the real test.
Tests:         test_golden_boundaries
<<< STORY-GUIDE
"""

import copy

import pytest

from ssa import errors, segment
from ssa.errors import SsaError

SENTENCES = [f"Sentence number {i}." for i in range(10)]


class FakeModel:
    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    def generate_json(self, prompt, seed, schema=None):
        self.calls.append((prompt, seed, schema))
        return copy.deepcopy(self.answer)


def entry(first, location="place"):
    return {
        "first_sentence": first,
        "location": location,
        "characters": ["A"],
        "actions": ["acts"],
        "prompt": "p",
    }


def spans(drafts):
    return [(d["first_sentence"], d["last_sentence"]) for d in drafts]


def test_every_sentence_in_one_scene():
    """US-SSA-E03-S01 C1, I1: contiguous scenes in text order cover every sentence once."""
    drafts = segment.segment(
        SENTENCES, FakeModel({"scenes": [entry(0), entry(4), entry(7)]}), seed=1
    )
    assert spans(drafts) == [(0, 3), (4, 6), (7, 9)]
    covered = [i for d in drafts for i in range(d["first_sentence"], d["last_sentence"] + 1)]
    assert covered == list(range(len(SENTENCES)))
    assert drafts[1]["source_text"] == " ".join(SENTENCES[4:7])


def test_no_cap_on_scene_count():
    """I2: one scene per sentence is allowed."""
    sentences = [f"S{i}." for i in range(60)]
    drafts = segment.segment(
        sentences, FakeModel({"scenes": [entry(i) for i in range(60)]}), seed=1
    )
    assert len(drafts) == 60


def test_starts_are_sorted_deduplicated_and_clamped():
    answer = {
        "scenes": [
            entry(7, "c"),
            entry(4, "b"),
            entry(4, "dup"),
            entry(-1, "neg"),
            entry(10, "out"),
        ]
    }
    drafts = segment.segment(SENTENCES, FakeModel(answer), seed=1)
    assert spans(drafts) == [(0, 6), (7, 9)]
    assert [d["location"] for d in drafts] == ["b", "c"]


def test_single_scene_when_model_gives_one_start():
    drafts = segment.segment(SENTENCES, FakeModel({"scenes": [entry(3)]}), seed=1)
    assert spans(drafts) == [(0, 9)]


def test_prompt_numbers_every_sentence_and_uses_the_schema():
    model = FakeModel({"scenes": [entry(0)]})
    segment.segment(SENTENCES, model, seed=5)
    prompt, seed, schema = model.calls[0]
    assert seed == 5 and schema == segment.SEGMENT_SCHEMA
    for i, sentence in enumerate(SENTENCES):
        assert f"[{i}] {sentence}" in prompt


@pytest.mark.parametrize(
    "answer",
    [{"scenes": []}, {"scenes": [{"first_sentence": 0}]}, {"scenes": [entry(50)]}, ["x"], {"x": 1}],
)
def test_unusable_answer(answer):
    with pytest.raises(SsaError) as info:
        segment.segment(SENTENCES, FakeModel(answer), seed=1)
    assert info.value.code == errors.MODEL_OUTPUT_INVALID


def test_no_sentences_is_a_segmentation_failure():
    with pytest.raises(SsaError) as info:
        segment.segment([], FakeModel({"scenes": [entry(0)]}), seed=1)
    assert info.value.code == errors.SEGMENTATION_FAILED


@pytest.mark.skip(reason="US-SSA-E03-S02 not implemented")
def test_golden_boundaries():
    """US-SSA-E03-S02 C1."""
