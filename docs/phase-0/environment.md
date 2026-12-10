# Environment

**Summary**
- Development: Windows PC with Python 3.11.8; target per SRS-A §2.2: Windows or Linux, Python CLI, offline.
- Pinned: Python 3.11, jsonschema 4.26.0 (validation), pytest, ruff. Local LLM: Ollama 0.40.21 on loopback with `mistral:latest` (7.2B, Q4_K_M), no Python dependency (US-SSA-E01-S03).
- Nothing was installed; only read-only version queries were run.

## Environments
| Environment | OS / platform | Architecture and hardware | Drivers, toolkits | Runtime | Services | Network / access | Other constraints | How found |
|---|---|---|---|---|---|---|---|---|
| Development | Windows 11 Pro (build 26300), 32 GB RAM | NVIDIA RTX 5070 Ti, Blackwell, compute capability 12.0, 16 GB VRAM | driver 621.40, CUDA 13.5 | Python 3.11.8, pip 26.0.1, pytest 9.0.2, git 2.55.0 | Ollama 0.40.21 at 127.0.0.1:11434, model `mistral:latest` | offline required at runtime | - | read-only queries on the user's PC: `python --version`, `pip --version`, `pytest --version`, `git --version`, `gh --version`, `ollama --version`, `ollama list`, `ollama show`, `nvidia-smi`, `systeminfo` |
| Target | Windows or Linux, CLI | same as development (assumed) | - | Python 3.11 | none | no network (NFR-003) | deterministic on same machine | SRS-A §2.2, SRS §2.2; assumption A-7, Q-5 |
| CI | none configured | - | - | - | - | - | - | repository has no CI files |

## Compatibility
| Library / tool | Why needed | Version chosen | Environment requirement | Source |
|---|---|---|---|---|
| Python | runtime | 3.11 (`>=3.11,<3.12`) | SRS baseline 3.11; dev has 3.11.8 | SRS §2.2, dev query |
| jsonschema | validate request/response against Draft 2020-12 schemas | 4.26.0 | Python >= 3.10 | PyPI metadata |
| pytest | tests | 9.2.0 (dev has 9.0.2, compatible) | Python >= 3.10 | PyPI metadata |
| ruff | lint/format | 0.17.6 | Python >= 3.7 | PyPI metadata |
| Ollama | local LLM runtime, seeded decoding, JSON output | 0.40.21 (installed) | Blackwell supported; reached only via loopback | user PC, docs.ollama.com/gpu |
| mistral:latest | model | 7.2B Q4_K_M, Apache-2.0 | fits 16 GB VRAM | `ollama show` |
| llama-cpp-python | (rejected) in-process runtime | - | official Windows wheels lack sm_120; would need a CUDA 12.8+ build | abetlen/llama-cpp-python issue #2028 |

## Runtime version
Python 3.11: required by the SRS and present on the development machine.

## Conflicts and resolutions
- In-process llama-cpp-python vs Blackwell on Windows: no official sm_120 wheel. Resolved by using the installed Ollama over loopback (owner decision, US-SSA-E01-S03).

## Assumptions to confirm
- A-7 Target = development machine (Q-5).
- Model quality for segmentation is not measured yet; a stronger model may be chosen when US-SSA-E03-S02 has golden tests.
