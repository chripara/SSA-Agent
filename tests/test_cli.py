"""Tests for the command-line entry point (US-SSA-E02-S01, US-SSA-E01-S01, US-SSA-E06-S03)."""

import json
import logging
import os
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from ssa import errors, pipeline
from ssa.cli import main
from ssa.errors import SsaError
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


def test_stdout_is_only_json(server, tmp_path):  # noqa: F811
    """US-SSA-E06-S03 C1, I1: in a real process stdout is one JSON line; logs go to stderr."""
    answer = (FIXTURES.parent / "scripts" / "ref-01.model-answer.json").read_text(encoding="utf-8")
    FakeOllama.reply = (200, {"response": answer, "done": True})
    env = {**os.environ, "SSA_MODEL_ID": "mistral:latest", "SSA_OLLAMA_URL": server}
    result = subprocess.run(
        [sys.executable, "-m", "ssa", "analyze", str(FIXTURES / "ref-01.json")],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.count("\n") == 1
    assert json.loads(result.stdout)["status"] == "succeeded"
    assert "template_version=" in result.stderr


def test_stray_output_during_analysis_goes_to_stderr(capsys, monkeypatch):
    """US-SSA-E06-S03 I1: text printed inside the analysis cannot reach stdout."""

    def noisy(request, model=None):
        print("progress 50%")
        raise SsaError(errors.MODEL_INFERENCE_FAILED, "model stopped")

    monkeypatch.setattr(pipeline, "analyze", noisy)
    code = main(["analyze", str(FIXTURES / "valid-minimal.json")])
    captured = capsys.readouterr()
    assert code == 1
    assert json.loads(captured.out)["error"]["code"] == "MODEL_INFERENCE_FAILED"
    assert "progress 50%" in captured.err and "progress" not in captured.out


@pytest.mark.parametrize(
    "argv", [[], ["analyze"], ["analyze", "a.json", "b.json"], ["segment", "a.json"]]
)
def test_argument_errors_answer_with_json(capsys, argv):
    """US-SSA-E06-S03 I1: wrong arguments give a failed JSON response, not only usage text."""
    code, response = run(capsys, *argv)
    assert code == 2
    assert response["status"] == "failed"
    assert response["error"]["code"] == "INVALID_INPUT"
    assert response["job_id"] == ""


def test_log_level_does_not_change_the_result(capsys, monkeypatch):
    """US-SSA-E06-S03 I2: logs never change or feed the result."""
    monkeypatch.delenv("SSA_MODEL_ID", raising=False)
    outputs = []
    for level in (logging.DEBUG, logging.CRITICAL):
        logging.getLogger().setLevel(level)
        outputs.append(run(capsys, "analyze", str(FIXTURES / "valid-minimal.json")))
    logging.getLogger().setLevel(logging.WARNING)
    assert outputs[0] == outputs[1]
