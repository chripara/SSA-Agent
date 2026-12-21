"""Tests for segmentation (US-SSA-E03-S01) and scenery-based boundaries (US-SSA-E03-S02)."""

import copy
import json
import os
from pathlib import Path

import pytest

from ssa import errors, segment
from ssa.errors import SsaError
from ssa.text import normalize_text, split_sentences

ANNOTATED = Path(__file__).parent / "fixtures" / "scripts" / "annotated"

SENTENCES = [f"Sentence number {i}." for i in range(10)]


class FakeModel:
    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    def generate_json(self, prompt, seed, schema=None):
        self.calls.append((prompt, seed, schema))
        return copy.deepcopy(self.answer)


class SamplingModel:
    """Returns answers[i] for the i-th call and records whether sampling was asked for."""

    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def generate_json(self, prompt, seed, schema=None, sample=False):
        self.calls.append((seed, sample))
        return copy.deepcopy(self.answers[len(self.calls) - 1])


def entry(first, location=None, characters=("A",), change="location"):
    return {
        "first_sentence": first,
        "change": change,
        "location": f"place {first}" if location is None else location,
        "characters": list(characters),
        "actions": [f"acts {first}"],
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


def boundaries(answer_scenes, sentences=SENTENCES):
    return [
        d["first_sentence"]
        for d in segment.segment(sentences, FakeModel({"scenes": answer_scenes}), seed=1)
    ]


def test_no_split_without_a_change():
    """US-SSA-E03-S02 I3: same location, same characters and no action change -> one scene."""
    scenes = [entry(0, "Kitchen, night"), entry(4, "kitchen night", change="none")]
    assert boundaries(scenes) == [0]
    drafts = segment.segment(SENTENCES, FakeModel({"scenes": scenes}), seed=1)
    assert drafts[0]["last_sentence"] == 9
    assert drafts[0]["actions"] == ["acts 0", "acts 4"]


def test_location_change_keeps_the_boundary():
    assert boundaries([entry(0, "kitchen"), entry(4, "station", change="none")]) == [0, 4]


def test_character_set_change_keeps_the_boundary():
    """SRS-A §8.3: names compared after NFC and case-folding; a new name starts a scene."""
    same = [entry(0, "office", ["Paul"]), entry(4, "office", ["PAUL"], change="none")]
    assert boundaries(same) == [0]
    grown = [entry(0, "office", ["Paul"]), entry(4, "office", ["Paul", "Irene"], change="none")]
    assert boundaries(grown) == [0, 4]


def test_a_subset_of_the_cast_is_not_a_change():
    """The model often lists only the active characters; leaving a name out is not an exit."""
    subset = [
        entry(0, "office", ["Paul", "Irene"]),
        entry(4, "office", ["Irene"], change="characters"),
    ]
    assert boundaries(subset) == [0]


def test_inside_one_slugline_block_the_slugline_decides_the_location():
    sentences = ["INT. OFFICE - DAY", "Paul sorts letters.", "He hums.", "Irene waves."]
    labels = [
        entry(0, "office, day", ["Paul"]),
        entry(2, "small office room", ["Paul"], change="location"),
    ]
    assert boundaries(labels, sentences) == [0]


def test_action_change_named_by_the_model_keeps_the_boundary():
    assert boundaries([entry(0, "gym", ["Kai"]), entry(4, "gym", ["Kai"], change="action")]) == [
        0,
        4,
    ]


def test_slugline_always_starts_a_scene():
    sentences = ["INT. GYM - NIGHT", "Kai stretches.", "EXT. STREET - NIGHT", "Kai runs."]
    drafts = segment.segment(sentences, FakeModel({"scenes": [entry(0, "gym", ["Kai"])]}), seed=1)
    assert [d["first_sentence"] for d in drafts] == [0, 2]
    assert drafts[1]["location"] == "STREET - NIGHT, exterior"
    same_place = [entry(0, "gym", ["Kai"]), entry(2, "gym", ["Kai"], change="none")]
    assert boundaries(same_place, sentences) == [0, 2]


def annotated():
    expected = json.loads((ANNOTATED / "expected.json").read_text(encoding="utf-8"))
    del expected["description"]
    return expected


def test_annotated_set_has_one_script_per_trigger_and_a_no_change_script():
    """US-SSA-E03-S02 I1: at least five annotated scripts."""
    assert set(annotated()) == {"location", "characters", "action", "no-change", "mixed"}
    for name, starts in annotated().items():
        sentences = split_sentences(
            normalize_text((ANNOTATED / f"{name}.txt").read_text(encoding="utf-8"))
        )
        assert starts[0] == 0 and all(0 <= s < len(sentences) for s in starts)


@pytest.mark.ollama
@pytest.mark.parametrize("name", ["location", "characters", "action", "no-change", "mixed"])
def test_golden_boundaries(name):
    """US-SSA-E03-S02 C1, I2 (opt-in, real model): detected starts match the annotation within +/-1 sentence (Q-9)."""
    from ssa.config import load_settings
    from ssa.llm import LocalModel

    if "SSA_MODEL_ID" not in os.environ:
        pytest.fail("set SSA_MODEL_ID to an installed Ollama model to run the ollama tests")
    sentences = split_sentences(
        normalize_text((ANNOTATED / f"{name}.txt").read_text(encoding="utf-8"))
    )
    settings = load_settings()  # SSA_SAMPLES > 1 runs the vote
    found = [
        d["first_sentence"]
        for d in segment.segment(sentences, LocalModel(settings), seed=7, samples=settings.samples)
    ]
    expected = annotated()[name]
    assert len(found) == len(expected), (found, expected)
    assert all(abs(f - e) <= 1 for f, e in zip(found, expected, strict=True)), (found, expected)


def test_one_sample_keeps_the_single_greedy_call():
    """Sampling vote: N=1 is today's behaviour, one call without sampling."""
    model = FakeModel({"scenes": [entry(0), entry(5)]})
    assert spans(segment.segment(SENTENCES, model, seed=7, samples=1)) == [(0, 4), (5, 9)]
    assert len(model.calls) == 1


def test_majority_of_samples_decides_the_starts():
    """Sampling vote: a start proposed by only one of three samples is dropped."""
    model = SamplingModel(
        [
            {"scenes": [entry(0), entry(3), entry(6)]},
            {"scenes": [entry(0), entry(6)]},
            {"scenes": [entry(0), entry(4), entry(6)]},
        ]
    )
    drafts = segment.segment(SENTENCES, model, seed=7, samples=3)
    assert spans(drafts) == [(0, 5), (6, 9)]
    assert model.calls == [(7, True), (8, True), (9, True)]


def test_kept_start_takes_its_fields_from_the_first_sample_that_has_it():
    model = SamplingModel(
        [
            {"scenes": [entry(0), entry(5, location="dock")]},
            {"scenes": [entry(0), entry(5, location="pier")]},
            {"scenes": [entry(0)]},
        ]
    )
    drafts = segment.segment(SENTENCES, model, seed=1, samples=3)
    assert drafts[1]["location"] == "dock"


def test_no_majority_falls_back_to_the_first_sample_opening():
    model = SamplingModel([{"scenes": [entry(2)]}, {"scenes": [entry(4)]}, {"scenes": [entry(6)]}])
    assert spans(segment.segment(SENTENCES, model, seed=1, samples=3)) == [(0, 9)]


def test_an_unusable_sample_fails_the_run():
    model = SamplingModel([{"scenes": [entry(0)]}, {"scenes": []}, {"scenes": [entry(0)]}])
    with pytest.raises(SsaError) as info:
        segment.segment(SENTENCES, model, seed=1, samples=3)
    assert info.value.code == errors.MODEL_OUTPUT_INVALID
