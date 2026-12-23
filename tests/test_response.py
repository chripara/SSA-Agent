"""Tests for responses: the failed envelope (US-SSA-E02-S01), the response contract (US-SSA-E05-S01, newer SRS §7) and the succeeded response (US-SSA-E01-S01)."""

import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from ssa import errors
from ssa.errors import SsaError
from ssa.request import Request
from ssa.response import RESPONSE_SCHEMA_VERSION, build_failed, build_succeeded, serialize

ROOT = Path(__file__).parent
SCHEMA = json.loads(
    (ROOT.parent / "src" / "ssa" / "schemas" / "response.schema.json").read_text(encoding="utf-8")
)
IMG_SCHEMA = json.loads(
    (ROOT / "fixtures" / "contracts" / "img-engine-generate-request.schema.json").read_text(
        encoding="utf-8"
    )
)
SAMPLE = json.loads(
    (ROOT / "fixtures" / "responses" / "succeeded-minimal.json").read_text(encoding="utf-8")
)

validator = Draft202012Validator(SCHEMA)
img_validator = Draft202012Validator(IMG_SCHEMA)


def scene(**changes) -> dict:
    response = copy.deepcopy(SAMPLE)
    response["output"]["scenes"][0].update(changes)
    return response


def errors_of(response: dict) -> list[str]:
    return [error.message for error in validator.iter_errors(response)]


def to_img_request(scene: dict) -> dict:
    """Map one SSA scene to an img-engine GenerateRequest, the way a downstream orchestrator would (no invented values)."""
    request = {
        "profile": "scene_frame",
        "num_images": 1,
        "prompt": scene["prompt"],
        "seed": scene["seed"],
    }
    if scene["lora"]["strength"] is not None:
        request["lora_strength"] = scene["lora"]["strength"]
    return request


def test_builds_failed_response():
    assert build_failed("job-0001", "INVALID_JOB_ID", "/job_id: too short") == {
        "schema_version": RESPONSE_SCHEMA_VERSION,
        "job_id": "job-0001",
        "status": "failed",
        "error": {"code": "INVALID_JOB_ID", "message": "/job_id: too short"},
    }


def test_serializes_sorted_compact_utf8():
    text = serialize({"b": 1, "a": "Café"})
    assert text == '{"a":"Café","b":1}'
    assert json.loads(text) == {"a": "Café", "b": 1}


def test_schema_is_valid_draft_2020_12():
    Draft202012Validator.check_schema(SCHEMA)


def test_sample_succeeded_response_is_valid():
    assert errors_of(SAMPLE) == []


def test_failed_response_is_valid():
    assert errors_of(build_failed("", "INVALID_JSON", "/: request is not valid JSON")) == []


@pytest.mark.parametrize(
    "field",
    [
        "index",
        "duration_s",
        "weight",
        "location",
        "characters",
        "actions",
        "camera_cues",
        "style_cues",
        "seed",
        "controlnet",
        "lora",
        "keyframes",
        "prompt",
    ],
)
def test_every_scene_field_is_required(field):
    response = copy.deepcopy(SAMPLE)
    del response["output"]["scenes"][0][field]
    assert errors_of(response)


@pytest.mark.parametrize(
    ("changes", "why"),
    [
        ({"duration_s": 0}, "duration must be positive"),
        ({"index": -1}, "index starts at 0"),
        ({"prompt": ""}, "prompt not empty"),
        ({"prompt": "x" * 601}, "prompt longer than the image engine accepts"),
        ({"seed": 2**32}, "seed above the image engine maximum"),
        ({"seed": -1}, "negative seed"),
        (
            {"controlnet": {"type": "segmentation", "strength": 0.5}},
            "controlnet type outside the image engine set",
        ),
        ({"controlnet": {"type": "depth"}}, "controlnet without strength"),
        (
            {"controlnet": {"type": "depth", "strength": None}},
            "controlnet type without a strength value",
        ),
        ({"controlnet": {"type": None, "strength": 0.4}}, "strength without a controlnet type"),
        ({"lora": {"name": "film-grain", "strength": 1.5}}, "lora strength above 1"),
        ({"keyframes": ["start", "end"]}, "keyframes must be an object"),
        ({"camera_cues": "wide shot"}, "camera cues are a list"),
        ({"extra": 1}, "unknown scene field"),
    ],
    ids=lambda v: v if isinstance(v, str) else None,
)
def test_rejects_invalid_scene_field(changes, why):
    assert errors_of(scene(**changes)), why


def test_succeeded_needs_output_and_failed_needs_error():
    succeeded = copy.deepcopy(SAMPLE)
    del succeeded["output"]
    failed = build_failed("job-0001", "INTERNAL_ERROR", "x")
    del failed["error"]
    assert errors_of(succeeded) and errors_of(failed)


def test_succeeded_needs_at_least_one_scene():
    response = copy.deepcopy(SAMPLE)
    response["output"]["scenes"] = []
    assert errors_of(response)


def test_contract_against_img_engine_generate_request():
    """US-SSA-E05-S01 C1/I2: every sample scene maps to a valid img-engine GenerateRequest (commit e4961fa)."""
    guidance = IMG_SCHEMA["$defs"]["GuidanceSettings"]
    guidance_validator = Draft202012Validator({**guidance, "$defs": IMG_SCHEMA["$defs"]})
    for item in SAMPLE["output"]["scenes"]:
        assert list(img_validator.iter_errors(to_img_request(item))) == []
        if item["controlnet"]["type"] is not None:
            settings = {
                "type": item["controlnet"]["type"],
                "strength": item["controlnet"]["strength"],
            }
            assert list(guidance_validator.iter_errors(settings)) == []


def test_controlnet_types_match_img_engine():
    ours = set(SCHEMA["$defs"]["controlnet"]["properties"]["type"]["enum"]) - {None}
    theirs = set(IMG_SCHEMA["$defs"]["GuidanceType"]["enum"])
    assert ours == theirs


REQUEST = Request(schema_version="1.0.0", job_id="job-0001", text="x", seed=1)


def test_builds_valid_succeeded_response():
    """US-SSA-E01-S01 I1: the succeeded response validates and echoes the job id."""
    scenes = copy.deepcopy(SAMPLE["output"]["scenes"])
    response = build_succeeded(REQUEST, scenes, 9.5)
    assert errors_of(response) == []
    assert response == SAMPLE


def test_invalid_succeeded_response_is_refused():
    """NFR-005: a response that breaks the schema is never emitted."""
    scenes = copy.deepcopy(SAMPLE["output"]["scenes"])
    scenes[0]["seed"] = -1
    with pytest.raises(SsaError) as info:
        build_succeeded(REQUEST, scenes, 9.5)
    assert info.value.code == errors.SCHEMA_VALIDATION_FAILED
    assert "/output/scenes/0/seed" in info.value.message
