"""Tests for the analysis pipeline (US-SSA-E01-S01 thin slice, US-SSA-E02-S03 single full pass) with a fake local model."""

import copy
import json
import os
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from ssa import enrich, errors, pipeline, segment
from ssa.durations import D_MIN_S
from ssa.errors import SsaError
from ssa.request import load_request
from ssa.text import split_sentences

FIXTURES = Path(__file__).parent / "fixtures"
SCHEMA = json.loads(
    (Path(pipeline.__file__).parent / "schemas" / "response.schema.json").read_text(
        encoding="utf-8"
    )
)
ANSWER = json.loads((FIXTURES / "scripts" / "ref-01.model-answer.json").read_text(encoding="utf-8"))
REQUIRED = SCHEMA["$defs"]["scene"]["required"]


class FakeModel:
    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    def generate_json(self, prompt, seed, schema=None):
        self.calls.append((prompt, seed, schema))
        return copy.deepcopy(self.answer)


def ref01():
    return load_request(FIXTURES / "requests" / "ref-01.json")


def test_reference_script_has_filled_scenes():
    """US-SSA-E01-S01 C1, I1, I2: ref-01 gives a schema-valid response, >= 1 scene, every field filled."""
    response = pipeline.analyze(ref01(), model=FakeModel(ANSWER))
    assert list(Draft202012Validator(SCHEMA).iter_errors(response)) == []
    assert response["status"] == "succeeded"
    assert response["job_id"] == "ref-01-run"
    scenes = response["output"]["scenes"]
    assert len(scenes) == 3
    for i, scene in enumerate(scenes):
        assert set(REQUIRED) <= set(scene)
        assert scene["index"] == i
        assert scene["location"] and scene["prompt"] and scene["actions"] and scene["characters"]
        assert scene["keyframes"]["start"] and scene["keyframes"]["end"]


def test_scenes_have_camera_cues():
    """US-SSA-E04-S02 C1: every scene of ref-01 has shot size, angle and movement."""
    scenes = pipeline.analyze(ref01(), model=FakeModel(ANSWER))["output"]["scenes"]
    assert scenes[0]["camera_cues"][0] == "wide shot"
    for scene in scenes:
        assert len(scene["camera_cues"]) == 3 and all(scene["camera_cues"])


def test_scenes_have_sorted_style_tags_with_user_tags():
    """US-SSA-E04-S03 C1, I3: every scene has sorted tags, including the request's user tags."""
    request = ref01()
    request = type(request)(**{**request.__dict__, "style_tags": ("noir",)})
    scenes = pipeline.analyze(request, model=FakeModel(ANSWER))["output"]["scenes"]
    for scene in scenes:
        tags = scene["style_cues"]
        assert tags == sorted(set(tags)) and "cinematic" in tags and "noir" in tags


def test_scenes_have_priority_weights():
    """US-SSA-E05-S03 C1: weights in (0,1], the most important scene is 1.0."""
    scenes = pipeline.analyze(ref01(), model=FakeModel(ANSWER))["output"]["scenes"]
    assert all(0 < scene["weight"] <= 1 for scene in scenes)
    assert max(scene["weight"] for scene in scenes) == 1.0


def test_controlnet_and_lora_hints_are_present():
    """US-SSA-E01-S01 I3: ControlNet and LoRA hints are present, empty in the thin slice."""
    scenes = pipeline.analyze(ref01(), model=FakeModel(ANSWER))["output"]["scenes"]
    for scene in scenes:
        assert scene["controlnet"] == {"type": None, "strength": None}
        assert scene["lora"] == {"name": None, "strength": None}


def test_cleans_model_answer():
    scenes = pipeline.analyze(ref01(), model=FakeModel(ANSWER))["output"]["scenes"]
    assert scenes[1]["characters"] == ["Nadia", "Tomas"]
    assert scenes[2]["characters"] == ["Tomas", "Nadia"]
    assert (
        scenes[2]["prompt"]
        == "open sea, noon, exterior: Tomas hauls the net, Nadia steers in the rain."
    )


def test_long_prompt_is_cut_at_a_word_boundary():
    """US-SSA-E04-S01: a long draft is cut to the duration band's word limit and 600 characters."""
    answer = copy.deepcopy(ANSWER)
    answer["scenes"][0]["prompt"] = " ".join(f"word{i}" for i in range(200))
    scene = pipeline.analyze(ref01(), model=FakeModel(answer))["output"]["scenes"][0]
    words = scene["prompt"].split()
    assert 0 < len(scene["prompt"]) <= 600 and scene["prompt"].endswith(".")
    assert len(words) <= enrich.max_words(scene["duration_s"])
    assert all(w.rstrip(".").startswith("word") or w.isalpha() for w in words[-3:])


def test_repeated_draft_prompt_is_cleaned():
    """US-SSA-E04-S01: doubled words in the draft do not reach the response."""
    answer = copy.deepcopy(ANSWER)
    answer["scenes"][0]["prompt"] = "wave " * 200
    prompt = pipeline.analyze(ref01(), model=FakeModel(answer))["output"]["scenes"][0]["prompt"]
    assert "wave wave" not in prompt and 10 <= len(prompt.split())


def test_durations_follow_text_length_and_sum_to_total():
    output = pipeline.analyze(ref01(), model=FakeModel(ANSWER))["output"]
    durations = [s["duration_s"] for s in output["scenes"]]
    assert all(d >= D_MIN_S for d in durations)
    assert durations[0] > durations[2]
    assert output["total_duration_s"] == pytest.approx(sum(durations), abs=1e-9)


def test_seeds_come_from_the_request_seed():
    model = FakeModel(ANSWER)
    scenes = pipeline.analyze(ref01(), model=model)["output"]["scenes"]
    assert model.calls[0][1] == 20261210
    assert [s["seed"] for s in scenes] == [20261210, 20261211, 20261212]


def test_seed_without_request_seed_is_stable_and_in_range(tmp_path, monkeypatch):
    monkeypatch.setenv("SSA_SEED_SECRET", "test-secret-0123456789")  # US-SSA-E06-S02
    data = json.loads((FIXTURES / "requests" / "ref-01.json").read_text(encoding="utf-8"))
    del data["input"]["options"]["determinism"]
    path = tmp_path / "r.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    first = pipeline.analyze(load_request(path), model=FakeModel(ANSWER))
    second = pipeline.analyze(load_request(path), model=FakeModel(ANSWER))
    assert first == second
    assert all(0 <= s["seed"] <= 4294967295 for s in first["output"]["scenes"])


def test_asks_the_model_with_numbered_sentences_and_a_schema():
    model = FakeModel(ANSWER)
    pipeline.analyze(ref01(), model=model)
    prompt, _, schema = model.calls[0]
    assert "[8] INT. BOAT CABIN - MORNING" in prompt
    assert schema == segment.SEGMENT_SCHEMA


def test_scenes_report_their_source_span():
    """US-SSA-E03-S01 (Q-8): coverage can be checked from the output."""
    scenes = pipeline.analyze(ref01(), model=FakeModel(ANSWER))["output"]["scenes"]
    assert [s["source_span"] for s in scenes] == [
        {"first_sentence": 0, "last_sentence": 7},
        {"first_sentence": 8, "last_sentence": 14},
        {"first_sentence": 15, "last_sentence": 18},
    ]


@pytest.mark.parametrize(
    "answer",
    [{"scenes": []}, {"scenes": [{"location": "x"}]}, ["not", "an", "object"], {"other": 1}],
)
def test_unusable_model_answer_is_reported(answer):
    with pytest.raises(SsaError) as info:
        pipeline.analyze(ref01(), model=FakeModel(answer))
    assert info.value.code == errors.MODEL_OUTPUT_INVALID


def test_scene_with_no_content_takes_its_prompt_from_the_script():
    answer = {
        "scenes": [
            {
                "first_sentence": 0,
                "change": "none",
                "location": " ",
                "characters": [],
                "actions": [],
                "prompt": " ",
            }
        ]
    }
    scene = pipeline.analyze(ref01(), model=FakeModel(answer))["output"]["scenes"][0]
    assert scene["prompt"].startswith("EXT. HARBOR PIER - DAWN Fog rolls over the water.")
    assert len(scene["prompt"]) <= 600


def test_one_request_yields_the_full_scene_list():
    """US-SSA-E02-S03 C1, I1: the scenes of one response cover every sentence of the script."""
    scenes = pipeline.analyze(ref01(), model=FakeModel(ANSWER))["output"]["scenes"]
    covered = [
        i
        for s in scenes
        for i in range(s["source_span"]["first_sentence"], s["source_span"]["last_sentence"] + 1)
    ]
    assert covered == list(range(len(split_sentences(ref01().text))))


@pytest.mark.parametrize(
    "spans",
    [[(0, 5), (7, 18)], [(0, 9), (8, 18)], [(0, 10)], [(1, 18)], [(5, 18), (0, 4)]],
    ids=["gap", "overlap", "short", "late-start", "out-of-order"],
)
def test_no_partial_success(monkeypatch, spans):
    """US-SSA-E02-S03 I3: succeeded only with the complete list; otherwise SEGMENTATION_FAILED."""

    def broken(sentences, model, seed, samples=1):
        return [
            {
                "first_sentence": a,
                "last_sentence": b,
                "source_text": "x",
                "location": "l",
                "characters": [],
                "actions": [],
                "prompt": "p",
            }
            for a, b in spans
        ]

    monkeypatch.setattr(pipeline, "segment", broken)
    with pytest.raises(SsaError) as info:
        pipeline.analyze(ref01(), model=FakeModel(ANSWER))
    assert info.value.code == errors.SEGMENTATION_FAILED


@pytest.mark.ollama
def test_real_model_on_reference_script():
    """Opt-in (pytest -m ollama): ref-01 through the real local model gives a schema-valid response.

    Same-output-twice is not checked here: the first answer after a cold model load can differ
    (seen on the PC); determinism belongs to US-SSA-E06-S02 (Q-16).
    """
    if "SSA_MODEL_ID" not in os.environ:
        pytest.fail("set SSA_MODEL_ID to an installed Ollama model to run the ollama tests")
    response = pipeline.analyze(ref01())
    assert list(Draft202012Validator(SCHEMA).iter_errors(response)) == []
    assert len(response["output"]["scenes"]) >= 1


def test_sample_count_from_settings_reaches_segmentation(monkeypatch):
    """Sampling vote: SSA_SAMPLES is passed to the segmentation when the pipeline builds the model."""
    from ssa.config import Settings

    seen = {}

    def fake_segment(sentences, model, seed, samples=1):
        seen["samples"] = samples
        raise SsaError(errors.SEGMENTATION_FAILED, "stop here")

    monkeypatch.setattr(pipeline, "load_settings", lambda: Settings(model_id="m", samples=3))
    monkeypatch.setattr(pipeline, "segment", fake_segment)
    with pytest.raises(SsaError):
        pipeline.analyze(ref01())
    assert seen == {"samples": 3}
