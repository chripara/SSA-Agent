# Environment

**Summary**
- Development: Windows PC with Python 3.11.8; target per SRS-A §2.2: Windows or Linux, Python CLI, offline.
- Pinned: Python 3.11, jsonschema 4.26.0 (validation), pytest, ruff. The local LLM runtime (llama-cpp-python) is planned but not pinned until the GPU and model are known (Q-5).
- Nothing was installed; only read-only version queries were run.

## Environments
| Environment | OS / platform | Architecture and hardware | Drivers, toolkits | Runtime | Services | Network / access | Other constraints | How found |
|---|---|---|---|---|---|---|---|---|
| Development | Windows (user PC) | unknown CPU/GPU | unknown | Python 3.11.8, pip 26.0.1, pytest 9.0.2, git 2.55.0 | none | offline required at runtime | - | read-only queries on the user's PC: `python --version`, `pip --version`, `pytest --version`, `git --version`, `gh --version` |
| Target | Windows or Linux, CLI | same as development (assumed) | - | Python 3.11 | none | no network (NFR-003) | deterministic on same machine | SRS-A §2.2, SRS §2.2; assumption A-7, Q-5 |
| CI | none configured | - | - | - | - | - | - | repository has no CI files |

## Compatibility
| Library / tool | Why needed | Version chosen | Environment requirement | Source |
|---|---|---|---|---|
| Python | runtime | 3.11 (`>=3.11,<3.12`) | SRS baseline 3.11; dev has 3.11.8 | SRS §2.2, dev query |
| jsonschema | validate request/response against Draft 2020-12 schemas | 4.26.0 | Python >= 3.10 | PyPI metadata |
| pytest | tests | 9.2.0 (dev has 9.0.2, compatible) | Python >= 3.10 | PyPI metadata |
| ruff | lint/format | 0.17.6 | Python >= 3.7 | PyPI metadata |
| llama-cpp-python | in-process local LLM (GGUF), seeded decoding | not pinned (Q-5) | build depends on CPU/CUDA; must match driver | PyPI metadata (0.3.38, MIT) |

## Runtime version
Python 3.11: required by the SRS and present on the development machine.

## Conflicts and resolutions
None found.

## Assumptions to confirm
- A-7 Target = development machine (Q-5).
- GPU, VRAM and model file unknown (Q-5).
