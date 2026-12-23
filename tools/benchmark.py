"""Benchmark one analysis of the 7,500-word fixture (US-SSA-E06-S01).

Run on the reference machine with Ollama running and SSA_MODEL_ID set:
    python tools/benchmark.py
It wraps tests/fixtures/scripts/long-7500.txt in a request (fixed seed), runs `python -m ssa
analyze` in a child process and prints one JSON result: words, scenes, status, wall time, the
analyzer's peak memory, the memory of the model loaded in Ollama (/api/ps), hardware and
versions, the limits and pass. Exit 0 when the run succeeded within T_PROC_S and T_MEM_MB
(Q-15: 300 s, 16 GB = 16,000 MB for analyzer plus model), otherwise 1. Each release records the
result in docs/benchmarks.md. The child's stdout is the analyzer's response; it is not kept.
"""

import json
import os
import platform
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "scripts" / "long-7500.txt"
T_PROC_S = 300.0
T_MEM_MB = 16_000.0
MB = 1_000_000


def build_request() -> dict:
    """Return the benchmark request: the long fixture, fixed job id and seed."""
    return {
        "schema_version": "1.0.0",
        "job_id": "benchmark-7500",
        "request_type": "analyze_script",
        "input": {
            "script_document": {"text": FIXTURE.read_text(encoding="utf-8")},
            "options": {"language": "en", "determinism": {"seed": 7500}},
        },
    }


def within_limits(elapsed_s: float, peak_mb: float, model_mb: float, status: str) -> bool:
    """True when the analysis succeeded within T_PROC_S and analyzer plus model fit T_MEM_MB."""
    return status == "succeeded" and elapsed_s <= T_PROC_S and peak_mb + model_mb <= T_MEM_MB


def hardware() -> dict:
    """Describe the machine: OS, CPU, Python, GPU (nvidia-smi, if present) and Ollama version."""
    return {
        "os": platform.platform(),
        "cpu": platform.processor() or platform.machine(),
        "python": platform.python_version(),
        "gpu": _command(
            ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"]
        ),
        "ollama": _ollama("/api/version").get("version", ""),
    }


def run() -> dict:
    """Run the benchmark once and return the result dict (see module docstring)."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "request.json"
        request = build_request()
        path.write_text(json.dumps(request), encoding="utf-8")
        start = time.perf_counter()
        child = subprocess.Popen(
            [sys.executable, "-m", "ssa", "analyze", str(path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
        )
        out, _ = child.communicate()
        elapsed = time.perf_counter() - start
        peak_mb = _peak_mb(child)
    response = json.loads(out) if out.strip() else {"status": "failed"}
    models = _ollama("/api/ps").get("models", [])
    model_id = os.environ.get("SSA_MODEL_ID", "")
    loaded = next((m for m in models if m.get("name") == model_id), models[0] if models else {})
    model_mb = loaded.get("size", 0) / MB
    status = response.get("status", "failed")
    return {
        "words": len(request["input"]["script_document"]["text"].split()),
        "scenes": len(response.get("output", {}).get("scenes", [])),
        "status": status,
        "error": response.get("error", {}).get("code", ""),
        "elapsed_s": round(elapsed, 1),
        "analyzer_peak_mb": round(peak_mb, 1),
        "model": model_id,
        "samples": int(os.environ.get("SSA_SAMPLES", "1") or 1),
        "model_mb": round(model_mb, 1),
        "model_vram_mb": round(loaded.get("size_vram", 0) / MB, 1),
        "hardware": hardware(),
        "limits": {"t_proc_s": T_PROC_S, "t_mem_mb": T_MEM_MB},
        "pass": within_limits(elapsed, peak_mb, model_mb, status),
    }


def _peak_mb(child: subprocess.Popen) -> float:
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (name, ctypes.c_size_t)
                for name in (
                    "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                    "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                    "PagefileUsage", "PeakPagefileUsage",
                )
            ]  # fmt: skip

        counters = Counters(cb=ctypes.sizeof(Counters))
        ok = ctypes.windll.psapi.GetProcessMemoryInfo(
            wintypes.HANDLE(int(child._handle)), ctypes.byref(counters), counters.cb
        )
        return counters.PeakWorkingSetSize / MB if ok else 0.0
    import resource

    peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return peak / MB if sys.platform == "darwin" else peak * 1024 / MB


def _ollama(path: str) -> dict:
    url = os.environ.get("SSA_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/") + path
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(url, timeout=5) as reply:
            return json.loads(reply.read())
    except (OSError, ValueError):
        return {}


def _command(argv: list[str]) -> str:
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=10, check=False)
    except OSError:
        return ""
    return done.stdout.strip()


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["pass"] else 1)
