# Benchmarks

Measured with `python tools/benchmark.py` (US-SSA-E06-S01) on the 7,500-word fixture `tests/fixtures/scripts/long-7500.txt`, one cold-cache run, fixed seed 7500. Limits (Q-15 defaults, until measured otherwise): wall time `T_PROC` 300 s; memory `T_MEM` 16 GB (16,000 MB) for the analyzer process plus the model loaded in Ollama. One row per release.

## Reference hardware
Development PC (docs/phase-0/environment.md): Windows 11 Pro, 32 GB RAM, NVIDIA RTX 5070 Ti (16 GB VRAM), Python 3.11, Ollama on loopback, model `mistral:latest` (7.2B, Q4_K_M).

## Results
| Date | Version (commit) | Words | Scenes | Status | Wall time (s) | Analyzer peak (MB) | Model (MB, of which VRAM) | Pass |
|---|---|---|---|---|---|---|---|---|
| 2026-12-10 | 18cf8d9 | 7536 | 138 | succeeded | 297.3 | 31.2 | 5630.4 (5630.4) | yes |
| 2026-12-21 | 7111e87 (SSA_SAMPLES=1) | 7536 | 125 | succeeded | 101.6 | 31.1 | 5613.6 (5613.6) | yes |
| 2026-12-21 | 7111e87 (SSA_SAMPLES=3) | 7536 | 0 | failed (MODEL_INFERENCE_FAILED) | 300.5 | 31.4 | 5613.6 (5613.6) | no |
