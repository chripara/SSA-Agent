"""Tests for the command-line entry point (US-SSA-E02-S01, US-SSA-E01-S01)."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from ssa.cli import main
from tests.test_llm import FakeOllama, server  # noqa: F401 - fixture

FIXTURES = Path(__file__).parent / "fixtures" / "requests"
SCHEMA = json.loads(
    (Path(__file__).parent.parent / "src" / "ssa" / "schemas" / "response.schema.json").read_text(
        encoding="utf-8"
    )
)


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


def test_valid_request_without_model_setting_fails(capsys, monkeypatch):
    """A valid request with no SSA_MODEL_ID ends with MODEL_NOT_CONFIGURED, exit 1, one JSON document."""
    monkeypatch.delenv("SSA_MODEL_ID", raising=False)
    code, response = run(capsys, "analyze", str(FIXTURES / "valid-minimal.json"))
    assert code == 1
    assert response["job_id"] == "job-0001"
    assert response["error"]["code"] == "MODEL_NOT_CONFIGURED"


def test_prints_succeeded_response(server, capsys, monkeypatch):  # noqa: F811
    """US-SSA-E01-S01 C1 end to end: request file -> fake local model on 127.0.0.1 -> succeeded JSON, exit 0."""
    answer = (FIXTURES.parent / "scripts" / "ref-01.model-answer.json").read_text(encoding="utf-8")
    FakeOllama.reply = (200, {"response": answer, "done": True})
    monkeypatch.setenv("SSA_MODEL_ID", "mistral:latest")
    monkeypatch.setenv("SSA_OLLAMA_URL", server)
    code, response = run(capsys, "analyze", str(FIXTURES / "ref-01.json"))
    assert code == 0
    assert response["status"] == "succeeded"
    assert len(response["output"]["scenes"]) == 3
    assert list(Draft202012Validator(SCHEMA).iter_errors(response)) == []


def test_model_failure_gives_failed_response(server, capsys, monkeypatch):  # noqa: F811
    FakeOllama.reply = (200, {"response": '{"scenes": []}', "done": True})
    monkeypatch.setenv("SSA_MODEL_ID", "mistral:latest")
    monkeypatch.setenv("SSA_OLLAMA_URL", server)
    code, response = run(capsys, "analyze", str(FIXTURES / "ref-01.json"))
    assert code == 1
    assert response["error"]["code"] == "MODEL_OUTPUT_INVALID"


@pytest.mark.skip(reason="US-SSA-E06-S03 not implemented")
def test_stdout_is_only_json():
    """US-SSA-E06-S03 I1 JSON-only stdout."""
