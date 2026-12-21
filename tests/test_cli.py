"""Tests for the command-line entry point (US-SSA-E02-S01)."""

import json
from pathlib import Path

import pytest

from ssa.cli import main

FIXTURES = Path(__file__).parent / "fixtures" / "requests"


def run(capsys, *argv: str) -> tuple[int, dict]:
    code = main(list(argv))
    out = capsys.readouterr().out
    assert out.endswith("\n") and out.count("\n") == 1
    return code, json.loads(out)


def test_failed_response_for_invalid_request(tmp_path, capsys):
    path = tmp_path / "request.json"
    data = json.loads((FIXTURES / "valid-minimal.json").read_text(encoding="utf-8"))
    data["job_id"] = "abc"
    path.write_text(json.dumps(data), encoding="utf-8")
    code, response = run(capsys, "analyze", str(path))
    assert code == 2
    assert response == {
        "schema_version": "1.0.0",
        "job_id": "abc",
        "status": "failed",
        "error": {"code": "INVALID_JOB_ID", "message": response["error"]["message"]},
    }
    assert response["error"]["message"].startswith("/job_id")


def test_failed_response_for_missing_file(tmp_path, capsys):
    code, response = run(capsys, "analyze", str(tmp_path / "missing.json"))
    assert code == 2
    assert response["error"]["code"] == "INVALID_INPUT"
    assert response["job_id"] == ""


def test_valid_request_reaches_analysis(capsys):
    """Until US-SSA-E01-S01 the analysis is a stub: the CLI reports INTERNAL_ERROR, exit 1, still one JSON document."""
    code, response = run(capsys, "analyze", str(FIXTURES / "valid-minimal.json"))
    assert code == 1
    assert response["job_id"] == "job-0001"
    assert response["error"]["code"] == "INTERNAL_ERROR"


@pytest.mark.skip(reason="US-SSA-E01-S01 not implemented")
def test_prints_succeeded_response():
    """US-SSA-E01-S01 C1 end to end."""


@pytest.mark.skip(reason="US-SSA-E06-S03 not implemented")
def test_stdout_is_only_json():
    """US-SSA-E06-S03 I1 JSON-only stdout."""
