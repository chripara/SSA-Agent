"""Tests for determinism (US-SSA-E06-S02): canonical JSON, output hash, seed derivation, warm-up."""

import copy
import json
import logging
import os
import urllib.request
from pathlib import Path

import pytest

from ssa import determinism, errors, pipeline
from ssa.errors import SsaError
from ssa.request import load_request
from ssa.response import serialize

FIXTURES = Path(__file__).parent / "fixtures"
SAMPLE = json.loads((FIXTURES / "responses" / "succeeded-minimal.json").read_text(encoding="utf-8"))
ANSWER = json.loads((FIXTURES / "scripts" / "ref-01.model-answer.json").read_text(encoding="utf-8"))
SECRET = "test-secret-0123456789"


class FakeModel:
    def generate_json(self, prompt, seed, schema=None):
        return copy.deepcopy(ANSWER)


def request_file(tmp_path, text=None, seed=True):
    data = json.loads((FIXTURES / "requests" / "ref-01.json").read_text(encoding="utf-8"))
    if text is not None:
        data["input"]["script_document"]["text"] = text
    if not seed:
        del data["input"]["options"]["determinism"]
    path = tmp_path / f"r{len(list(tmp_path.iterdir()))}.json"
    path.write_bytes(json.dumps(data, ensure_ascii=False).encode("utf-8"))
    return load_request(path)


def test_canonical_json_is_sorted_compact_utf8():
    """I2: canonical JSON is defined: sorted keys, no spaces, UTF-8 kept, shortest float form."""
    assert (
        determinism.canonical_json({"b": 1.50, "a": ["é", None, True]})
        == '{"a":["é",null,true],"b":1.5}'
    )


def test_canonical_json_refuses_nan():
    with pytest.raises(ValueError):
        determinism.canonical_json({"x": float("nan")})


def test_serialize_is_canonical():
    assert serialize(SAMPLE) == determinism.canonical_json(SAMPLE)


def test_golden_hash():
    """I3: the sample response always hashes to the same value."""
    assert (
        determinism.output_hash(SAMPLE)
        == "3074fc60d6c8f0d9fc3442d9e4f72d53c3b17111e7afc456a21f11574af73bb1"
    )


def test_same_request_same_hash(tmp_path):
    """C1, I1: the same request analyzed 10 times gives one hash."""
    request = request_file(tmp_path)
    hashes = {
        determinism.output_hash(pipeline.analyze(request, model=FakeModel())) for _ in range(10)
    }
    assert len(hashes) == 1


def test_inputs_differing_only_in_normalization_give_same_hash(tmp_path):
    """US-SSA-E02-S01 I3 on the full output (Q-4)."""
    text = (FIXTURES / "scripts" / "ref-01.txt").read_text(encoding="utf-8")
    plain = request_file(tmp_path, text=text)
    messy = request_file(tmp_path, text=text.replace("\n", "  \r\n") + "\r\n\r\n")
    assert determinism.output_hash(
        pipeline.analyze(plain, model=FakeModel())
    ) == determinism.output_hash(pipeline.analyze(messy, model=FakeModel()))


def test_request_seed_is_the_master_seed():
    assert determinism.master_seed(42, "job-0001", None) == 42
    assert determinism.master_seed(2**64 + 5, "job-0001", None) == 5


def test_master_seed_from_secret_is_hmac_sha256_truncated_to_64_bits():
    """SRS-A §9.1: HMAC-SHA256(secret, job_id), first 8 bytes big-endian."""
    assert determinism.master_seed(None, "job-0001", SECRET) == 13492847091899941930
    first = determinism.master_seed(None, "job-0001", SECRET)
    assert first == determinism.master_seed(None, "job-0001", SECRET)
    assert first != determinism.master_seed(None, "job-0002", SECRET)
    assert 0 <= first < 2**64


def test_no_seed_and_no_secret_is_refused(monkeypatch):
    monkeypatch.delenv("SSA_SEED_SECRET", raising=False)
    with pytest.raises(SsaError) as info:
        determinism.load_seed_secret()
    assert info.value.code == errors.DETERMINISM_CONFIG_INVALID


def test_short_secret_is_refused_without_echoing_it(monkeypatch):
    monkeypatch.setenv("SSA_SEED_SECRET", "short-key")
    with pytest.raises(SsaError) as info:
        determinism.load_seed_secret()
    assert info.value.code == errors.DETERMINISM_CONFIG_INVALID
    assert "short-key" not in info.value.message


def test_pipeline_uses_secret_when_request_has_no_seed(tmp_path, monkeypatch):
    monkeypatch.setenv("SSA_SEED_SECRET", SECRET)
    request = request_file(tmp_path, seed=False)
    scenes = pipeline.analyze(request, model=FakeModel())["output"]["scenes"]
    master = determinism.master_seed(None, request.job_id, SECRET)
    assert scenes[0]["seed"] == master % 2**32


def test_pipeline_without_seed_or_secret_fails(tmp_path, monkeypatch):
    monkeypatch.delenv("SSA_SEED_SECRET", raising=False)
    with pytest.raises(SsaError) as info:
        pipeline.analyze(request_file(tmp_path, seed=False), model=FakeModel())
    assert info.value.code == errors.DETERMINISM_CONFIG_INVALID


def test_secret_not_needed_when_request_has_seed(tmp_path, monkeypatch):
    monkeypatch.delenv("SSA_SEED_SECRET", raising=False)
    assert pipeline.analyze(request_file(tmp_path), model=FakeModel())["status"] == "succeeded"


def test_template_version_is_logged(tmp_path, caplog):
    """SRS-A §9.5: the prompt template version appears in the logs."""
    with caplog.at_level(logging.INFO, logger="ssa.pipeline"):
        pipeline.analyze(request_file(tmp_path), model=FakeModel())
    assert f"template_version={pipeline.TEMPLATE_VERSION}" in caplog.text


@pytest.mark.ollama
def test_real_model_same_hash_from_cold_start(tmp_path):
    """Opt-in (pytest -m ollama): unload the model, then three analyses give one hash."""
    from ssa.config import load_settings

    if "SSA_MODEL_ID" not in os.environ:
        pytest.fail("set SSA_MODEL_ID to an installed Ollama model to run the ollama tests")
    settings = load_settings()
    unload = json.dumps({"model": settings.model_id, "keep_alive": 0}).encode()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    opener.open(
        urllib.request.Request(f"{settings.ollama_url}/api/generate", data=unload), timeout=60
    ).read()
    request = request_file(tmp_path)
    hashes = [determinism.output_hash(pipeline.analyze(request)) for _ in range(3)]
    assert len(set(hashes)) == 1, hashes
