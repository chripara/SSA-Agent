"""Tests for the local model adapter against a fake Ollama server on 127.0.0.1 (US-SSA-E01-S03)."""

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from ssa import errors, llm
from ssa.config import Settings
from ssa.errors import SsaError
from ssa.llm import LocalModel


class FakeOllama(BaseHTTPRequestHandler):
    reply: tuple[int, dict] = (200, {"response": '{"scenes": 1}', "done": True})
    requests: list = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FakeOllama.requests.append((self.path, body))
        status, payload = FakeOllama.reply
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@pytest.fixture
def server():
    FakeOllama.requests = []
    FakeOllama.reply = (200, {"response": '{"scenes": 1}', "done": True})
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), FakeOllama)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()


def model(url: str) -> LocalModel:
    return LocalModel(Settings(model_id="qwen3:8b", ollama_url=url, timeout_s=5.0))


def test_sends_deterministic_request_and_parses_json(server):
    assert model(server).generate_json("Split this script.", seed=42) == {"scenes": 1}
    path, body = FakeOllama.requests[-1]
    assert path == "/api/generate"
    assert body["model"] == "qwen3:8b"
    assert body["stream"] is False
    assert body["format"] == "json"
    assert body["options"]["temperature"] == 0
    assert body["options"]["seed"] == 42


def test_passes_a_json_schema_as_format(server):
    schema = {"type": "object", "properties": {"scenes": {"type": "integer"}}}
    model(server).generate_json("x", seed=1, schema=schema)
    assert FakeOllama.requests[-1][1]["format"] == schema


def test_ignores_proxy_settings_for_the_local_runtime(server, monkeypatch):
    monkeypatch.setenv("HTTP_PROXY", "http://proxy.invalid:3128")
    monkeypatch.setenv("http_proxy", "http://proxy.invalid:3128")
    assert model(server).generate_json("x", seed=1) == {"scenes": 1}


def test_warms_up_once_per_instance(server):
    """US-SSA-E06-S02: one short warm-up call with the same decoding options before the first real call."""
    local = model(server)
    local.generate_json("first", seed=3)
    local.generate_json("second", seed=3)
    assert len(FakeOllama.requests) == 3
    warm = FakeOllama.requests[0][1]
    assert warm["prompt"] == llm.WARM_UP_PROMPT
    assert warm["options"]["temperature"] == 0 and warm["options"]["top_k"] == 1
    assert warm["options"]["num_predict"] == llm.WARM_UP_TOKENS
    assert [r[1]["prompt"] for r in FakeOllama.requests[1:]] == ["first", "second"]


def test_model_not_found(server):
    FakeOllama.reply = (404, {"error": "model 'qwen3:8b' not found"})
    with pytest.raises(SsaError) as info:
        model(server).generate_json("x", seed=1)
    assert info.value.code == errors.MODEL_NOT_FOUND


def test_invalid_json_from_model(server):
    FakeOllama.reply = (200, {"response": "Sure! Here are the scenes:", "done": True})
    with pytest.raises(SsaError) as info:
        model(server).generate_json("x", seed=1)
    assert info.value.code == errors.MODEL_INFERENCE_FAILED


def test_runtime_not_running():
    with pytest.raises(SsaError) as info:
        model("http://127.0.0.1:9").generate_json("x", seed=1)
    assert info.value.code == errors.MODEL_INFERENCE_FAILED
    assert "127.0.0.1:9" in info.value.message


@pytest.mark.ollama
def test_real_local_ollama_answers_deterministically():
    """Opt-in (pytest -m ollama): needs the local Ollama and SSA_MODEL_ID; same seed twice gives the same JSON."""
    from ssa.config import load_settings

    if "SSA_MODEL_ID" not in os.environ:
        pytest.fail("set SSA_MODEL_ID to an installed Ollama model to run the ollama tests")
    local = LocalModel(load_settings())
    prompt = 'Return JSON {"location": <place>} for: INT. KITCHEN - NIGHT. Mara pours coffee.'
    assert local.generate_json(prompt, seed=7) == local.generate_json(prompt, seed=7)
