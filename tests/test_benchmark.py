"""Tests for the benchmark tool (US-SSA-E06-S01); the real run needs Ollama and is opt-in."""

import importlib.util
import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
SPEC = importlib.util.spec_from_file_location("benchmark", ROOT / "tools" / "benchmark.py")
benchmark = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(benchmark)


def test_request_wraps_the_long_fixture():
    """US-SSA-E06-S01 I2: the benchmark input is the 7,500-word fixture in a valid request."""
    from ssa.request import parse_request

    request = parse_request(json.dumps(benchmark.build_request()))
    assert len(request.text.split()) >= 7500
    assert request.seed is not None


@pytest.mark.parametrize(
    "elapsed, peak_mb, model_mb, status, ok",
    [
        (120.0, 300.0, 5000.0, "succeeded", True),
        (301.0, 300.0, 5000.0, "succeeded", False),
        (120.0, 300.0, 16_000.0, "succeeded", False),
        (120.0, 300.0, 5000.0, "failed", False),
    ],
)
def test_limits(elapsed, peak_mb, model_mb, status, ok):
    """US-SSA-E06-S01 I2, I3: pass only when succeeded, <= T_PROC and <= T_MEM (Q-15)."""
    assert benchmark.within_limits(elapsed, peak_mb, model_mb, status) is ok


def test_hardware_is_described():
    """US-SSA-E06-S01 I1: the result names the machine it ran on."""
    info = benchmark.hardware()
    assert info["os"] and info["python"] and "cpu" in info and "gpu" in info


@pytest.mark.ollama
def test_benchmark_on_reference_hardware():
    """US-SSA-E06-S01 C1: opt-in; 7,500 words within T_PROC and T_MEM on this machine."""
    assert os.environ.get("SSA_MODEL_ID"), "set SSA_MODEL_ID"
    result = benchmark.run()
    assert result["pass"], result
