"""Contract tests for request loading and validation (US-SSA-E02-S01, SRS-A §7.1, §7.3; codes in docs/error-codes.md)."""

import copy
import json
from pathlib import Path

import pytest

from ssa import errors
from ssa.errors import SsaError
from ssa.request import Request, load_request, parse_request

FIXTURES = Path(__file__).parent / "fixtures" / "requests"


def valid() -> dict:
    return json.loads((FIXTURES / "valid-minimal.json").read_text(encoding="utf-8"))


def without(data: dict, *path: str) -> dict:
    data = copy.deepcopy(data)
    node = data
    for key in path[:-1]:
        node = node[key]
    del node[path[-1]]
    return data


def with_value(data: dict, value, *path: str) -> dict:
    data = copy.deepcopy(data)
    node = data
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return data


def rejection(data) -> SsaError:
    raw = data if isinstance(data, str) else json.dumps(data)
    with pytest.raises(SsaError) as info:
        parse_request(raw)
    return info.value


def test_accepts_valid_request():
    request = load_request(FIXTURES / "valid-minimal.json")
    assert request == Request(
        schema_version="1.0.0",
        job_id="job-0001",
        text="INT. KITCHEN - NIGHT\nMara pours coffee and stares at the rain.",
        language="en",
        seed=42,
    )


def test_accepts_request_without_options():
    request = parse_request(json.dumps(without(valid(), "input", "options")))
    assert request.language == "en"
    assert request.seed is None


@pytest.mark.parametrize("job_id", ["a" * 8, "A" * 64, "Job_2026-12-10_x"])
def test_accepts_job_id_at_limits_and_full_charset(job_id):
    assert parse_request(json.dumps(with_value(valid(), job_id, "job_id"))).job_id == job_id


@pytest.mark.parametrize(
    ("data", "code", "pointer"),
    [
        (without(valid(), "request_type"), errors.MISSING_FIELD, "/request_type"),
        (without(valid(), "job_id"), errors.MISSING_FIELD, "/job_id"),
        (without(valid(), "input"), errors.MISSING_FIELD, "/input"),
        (
            without(valid(), "input", "script_document", "text"),
            errors.MISSING_FIELD,
            "/input/script_document/text",
        ),
        (with_value(valid(), True, "debug"), errors.UNKNOWN_FIELD, "/debug"),
        (
            with_value(valid(), [3, 7], "input", "scene_boundaries"),
            errors.UNKNOWN_FIELD,
            "/input/scene_boundaries",
        ),
        (
            with_value(valid(), "segment_script", "request_type"),
            errors.INVALID_REQUEST_TYPE,
            "/request_type",
        ),
        (
            with_value(valid(), "2.0.0", "schema_version"),
            errors.INVALID_SCHEMA_VERSION,
            "/schema_version",
        ),
        (with_value(valid(), "job-001", "job_id"), errors.INVALID_JOB_ID, "/job_id"),
        (with_value(valid(), "j" * 65, "job_id"), errors.INVALID_JOB_ID, "/job_id"),
        (with_value(valid(), "job 0001", "job_id"), errors.INVALID_JOB_ID, "/job_id"),
        (with_value(valid(), "job-ü-0001", "job_id"), errors.INVALID_JOB_ID, "/job_id"),
        (with_value(valid(), 12345678, "job_id"), errors.INVALID_JOB_ID, "/job_id"),
        (
            with_value(valid(), "", "input", "script_document", "text"),
            errors.EMPTY_SCRIPT,
            "/input/script_document/text",
        ),
        (
            with_value(valid(), " \n\t\r\n ", "input", "script_document", "text"),
            errors.EMPTY_SCRIPT,
            "/input/script_document/text",
        ),
        (
            with_value(valid(), "　 ", "input", "script_document", "text"),
            errors.EMPTY_SCRIPT,
            "/input/script_document/text",
        ),
        (
            with_value(valid(), "el", "input", "options", "language"),
            errors.UNSUPPORTED_LANGUAGE,
            "/input/options/language",
        ),
        (
            with_value(valid(), "abc", "input", "options", "determinism", "seed"),
            errors.INVALID_INPUT,
            "/input/options/determinism/seed",
        ),
        (
            with_value(valid(), 7, "input", "script_document", "text"),
            errors.INVALID_INPUT,
            "/input/script_document/text",
        ),
        (
            with_value(valid(), ["Noir"], "input", "options", "style_tags"),
            errors.INVALID_STYLE_TAGS,
            "/input/options/style_tags/0",
        ),
        (
            with_value(valid(), ["noir", "noir"], "input", "options", "style_tags"),
            errors.INVALID_STYLE_TAGS,
            "/input/options/style_tags",
        ),
        (
            with_value(valid(), "noir", "input", "options", "style_tags"),
            errors.INVALID_STYLE_TAGS,
            "/input/options/style_tags",
        ),
        (
            with_value(valid(), ["x" * 41], "input", "options", "style_tags"),
            errors.INVALID_STYLE_TAGS,
            "/input/options/style_tags/0",
        ),
        (
            with_value(valid(), [f"t{i}" for i in range(21)], "input", "options", "style_tags"),
            errors.INVALID_STYLE_TAGS,
            "/input/options/style_tags",
        ),
        ([valid()], errors.INVALID_INPUT, ""),
        ('{"schema_version": "1.0.0", "job_id": ', errors.INVALID_JSON, ""),
    ],
    ids=[
        "missing-request_type",
        "missing-job_id",
        "missing-input",
        "missing-text",
        "extra-top-field",
        "extra-input-field",
        "wrong-request_type",
        "wrong-schema_version",
        "job_id-7-chars",
        "job_id-65-chars",
        "job_id-space",
        "job_id-non-ascii",
        "job_id-number",
        "text-empty",
        "text-whitespace",
        "text-unicode-whitespace",
        "language-not-en",
        "seed-not-integer",
        "text-not-string",
        "style-tag-uppercase",
        "style-tags-duplicate",
        "style-tags-not-array",
        "style-tag-41-chars",
        "style-tags-21",
        "root-not-object",
        "not-json",
    ],
)
def test_rejects_invalid_request(data, code, pointer):
    error = rejection(data)
    assert (error.code, error.pointer) == (code, pointer)
    assert pointer in error.message


def test_reports_one_error_by_fixed_priority():
    data = with_value(without(valid(), "request_type"), "bad id", "job_id")
    assert rejection(data).code == errors.MISSING_FIELD


def test_empty_script_wins_over_lower_priority_errors():
    data = with_value(valid(), "  ", "input", "script_document", "text")
    data = with_value(data, "el", "input", "options", "language")
    assert rejection(data).code == errors.EMPTY_SCRIPT


def test_rejects_invalid_utf8_file(tmp_path):
    path = tmp_path / "request.json"
    path.write_bytes(b'{"job_id": "\xff\xfe"}')
    with pytest.raises(SsaError) as info:
        load_request(path)
    assert info.value.code == errors.INVALID_JSON


def test_rejects_missing_file(tmp_path):
    with pytest.raises(SsaError) as info:
        load_request(tmp_path / "missing.json")
    assert info.value.code == errors.INVALID_INPUT


def test_inputs_differing_only_in_normalization_give_the_same_request():
    plain = with_value(valid(), "Café scene\nMara waits.", "input", "script_document", "text")
    messy = with_value(
        valid(), "Café scene  \r\nMara waits.\t\r\n\r\n", "input", "script_document", "text"
    )
    assert parse_request(json.dumps(plain)) == parse_request(json.dumps(messy))


@pytest.mark.parametrize(
    "path",
    [
        ("scene_boundaries",),
        ("input", "scene_boundaries"),
        ("input", "script_document", "boundaries"),
        ("input", "options", "segmentation"),
        ("input", "options", "determinism", "scene_breaks"),
    ],
)
def test_rejects_boundary_override_field(path):
    """US-SSA-E03-S03 C1, I1: no field at any level can set scene boundaries."""
    data = with_value(valid(), [0, 3, 7], *path)
    error = rejection(data)
    assert error.code == errors.UNKNOWN_FIELD
    assert error.pointer == "/" + "/".join(path)


def test_only_documented_inputs_reach_the_analysis():
    """US-SSA-E03-S03 I2: the typed request carries only the documented fields."""
    assert set(Request.__dataclass_fields__) == {
        "schema_version",
        "job_id",
        "text",
        "language",
        "seed",
        "style_tags",
    }


def test_accepts_user_style_tags():
    """US-SSA-E04-S03 I3 (Q-11): input.options.style_tags reaches the request."""
    data = with_value(valid(), ["noir", "film grain"], "input", "options", "style_tags")
    assert parse_request(json.dumps(data)).style_tags == ("noir", "film grain")
    assert parse_request(json.dumps(valid())).style_tags == ()
