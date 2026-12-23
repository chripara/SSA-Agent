# Architecture

**Summary**
- A single Python 3.11 package with a CLI: read a request file, validate and normalize, segment with an in-process local LLM, enrich scenes, compute durations, weights and seeds, validate the response, print canonical JSON.
- One module per responsibility, plain functions and dataclasses, no classes for patterns that one function covers. Errors are one exception type carrying an SRS-A error code.
- No database, no network, no HTTP server in v1 (A-2).

## Flow
```mermaid
flowchart LR
  F[request.json] --> CLI[cli.py] --> R[request.py: parse, validate, normalize]
  R -- SsaError --> RESP
  R --> P[pipeline.py]
  P --> S[segment.py + llm.py]
  S --> E[enrich.py: prompt, camera, style]
  E --> D[durations.py / weights.py / determinism.py]
  D --> RESP[response.py: build, validate, canonical JSON]
  RESP --> OUT[stdout JSON + exit code]
```

## Patterns per area
| Area | Pattern | Reason | Rejected alternative |
|---|---|---|---|
| Entry | One CLI command `ssa analyze <file>` (argparse) | SRS-A §2.2 Python CLI, D-3 default | HTTP server (not needed in v1) |
| Validation | JSON Schema files + one validator function | §7.1 is a normative schema; schema stays the single source | Hand-written checks per field |
| Domain data | Frozen dataclasses (`Request`, `Scene`) | Typed, immutable, simple | Pydantic (extra dependency) |
| Engines | Plain module functions (`segment`, `refine_prompt` ...) | One way per job, easy to read | Strategy classes |
| LLM access | One adapter module `llm.py` with a `LocalModel` wrapper over Ollama's HTTP API on loopback (stdlib urllib, proxies ignored) | Single place for the third-party runtime; Blackwell support without a custom build | in-process llama-cpp-python |
| Errors | `SsaError(code, message, pointer)`; codes as constants in `errors.py`, table in `docs/error-codes.md` | codes in one place | Exception class per code |
| Configuration | `config.py` reads environment variables with defaults | Model path and secret are deployment data | Config files |
| Logging | stdlib `logging` to stderr | stdout carries only the response (E06-S03) | Log files |
| Output | `response.py` builds the dict, validates against the response schema, serializes canonically | NFR-005 gate, determinism | Serialize ad hoc |
| Tests | pytest, mirror of `src/ssa/`, fixtures under `tests/fixtures/` | python.md | unittest |

## Conventions
| Area | Convention | Example |
|---|---|---|
| Naming | modules and functions `snake_case`, dataclasses `PascalCase`, error codes `UPPER_SNAKE` constants without prefix (newer SRS style) | `load_request`, `Request`, `EMPTY_SCRIPT` |
| Structure | `src/` layout, one module per responsibility, no sub-packages until a module exceeds ~300 lines | `src/ssa/request.py` |
| Errors | raise `SsaError`; only `cli.py` turns it into a failed response and exit code | `raise SsaError(INVALID_JOB_ID, "job_id too short", "/job_id")` |
| Exit codes | 0 succeeded, 2 rejected request, 1 failed analysis (including `INTERNAL_ERROR`) | - |
| Data flow | dicts only at the edges (JSON in/out); dataclasses inside | `Request.text` |
| Configuration | env vars `SSA_MODEL_ID`, `SSA_OLLAMA_URL`, `SSA_LLM_TIMEOUT_S`, later `SSA_SEED_SECRET` | - |
| Logging | `logging.getLogger(__name__)`, stderr, never the script text or the secret | - |
| Tests | `tests/test_<module>.py`, test name = behaviour, parametrize variants | `test_rejects_job_id_with_space` |
| JSON | UTF-8, sorted keys, no insignificant whitespace for canonical output; pretty only with `--pretty` | - |

## Folder tree
```
src/ssa/
  __init__.py  cli.py  errors.py  request.py  text.py  language.py
  config.py  llm.py  segment.py  enrich.py  vocab.py
  durations.py  weights.py  determinism.py  response.py  pipeline.py
  schemas/request.schema.json  schemas/response.schema.json
tests/
  test_<module>.py ...
  fixtures/requests/  fixtures/scripts/  fixtures/contracts/
tools/benchmark.py
stories/  docs/phase-0/  docs/run-log/  docs/sources/
```

## Skeleton manifest
| Path | Kind | Responsibility | Used by stories | Shared? | Stub/real |
|---|---|---|---|---|---|
| `pyproject.toml` | setup | package, pinned versions, pytest and ruff config | all | yes | real |
| `src/ssa/__init__.py` | package | version string | all | yes | real |
| `src/ssa/cli.py` | entry | `ssa analyze <file>`; prints response; exit codes | E02-S01, E01-S01, E06-S03 | yes | real |
| `src/ssa/errors.py` | errors | `SsaError`, error codes (table in `docs/error-codes.md`) | E02-S01 (creates), all | yes | real |
| `src/ssa/request.py` | service | parse, validate, normalize -> `Request` | E02-S01, E01-S02 | no | real (E02-S01 part) |
| `src/ssa/text.py` | helper | `normalize_text`, `split_sentences` | E02-S01, E03-S01 | yes | real |
| `src/ssa/schemas/request.schema.json` | schema | SRS-A §7.1 + §7.3 rules | E02-S01, E03-S03, E04-S03 | yes | real |
| `src/ssa/schemas/response.schema.json` | schema | envelope SRS-A §7.2, scene fields newer SRS §7 | E05-S01, E01-S01 | yes | real |
| `src/ssa/language.py` | engine | English detection | E01-S02 | no | real |
| `src/ssa/config.py` | config | env settings, loopback check | E01-S03, E06-S02 | yes | real |
| `src/ssa/llm.py` | adapter | Ollama client, seeded JSON generation | E01-S03, E01-S01, E06-S02 | yes | real |
| `src/ssa/segment.py` | engine | sentences -> scene drafts | E03-S01, E03-S02, E02-S02, E02-S03 | no | real |
| `src/ssa/enrich.py` | engine | prompt, camera, style per scene | E04-S01..S03, E01-S01 | no | real |
| `src/ssa/vocab.py` | constants | camera and style vocabularies | E04-S02, E04-S03 | no | real |
| `src/ssa/durations.py` | engine | durations and total | E05-S02 | no | real |
| `src/ssa/weights.py` | engine | priority weights | E05-S03 | no | real |
| `src/ssa/determinism.py` | helper | seed derivation, canonical JSON, output hash | E06-S02, E01-S01 | yes | real |
| `src/ssa/response.py` | service | build and validate response | E01-S01, E05-S01, E02-S01 (failed response) | yes | real |
| `src/ssa/pipeline.py` | service | `analyze(request) -> dict` | E01-S01, E02-S03, E04, E05-S02, E05-S03 | no | real |
| `docs/error-codes.md` | document | error code table | E02-S01 (creates), all later codes | yes | real |
| `tools/make_long_script.py` | tool | rebuilds the 7,500-word fixture | E02-S02 | no | real |
| `tools/benchmark.py` | tool | timing and memory | E06-S01 | no | real |
| `docs/benchmarks.md` | document | benchmark method, limits, results per release | E06-S01 | no | real |
| `tests/fixtures/scripts/ref-01.txt`, `ref-01.model-answer.json`, `requests/ref-01.json` | test fixture | reference script, fake model answer, request | E01-S01 | no | real |
| `tests/fixtures/contracts/img-engine-generate-request.schema.json` | test fixture | img-engine request contract (generated, pinned commit) | E05-S01 | no | real |
| `tests/test_*.py` | tests | one test per criterion (opt-in `ollama` tests need the local model) | per module | - | real |

## Deliberate duplications
None yet.

## Decisions log
- R1: SRS-A is the normative contract (A-1, Q-1).
- R1: CLI only, synchronous (A-2, Q-3).
- R1: `options` lives inside `input` as in SRS-A §7.1.
- R2: error codes follow the newer SRS `.md` §9 plus one code per validation case, documented in `docs/error-codes.md` (Q-1 answer).
- E05-S01: response scene fields follow the newer SRS §7; controlnet, lora and keyframes are objects; seed is 32-bit to fit img-engine (Q-18 answered).
- E01-S03: local LLM through the installed Ollama on loopback; no in-process runtime (A-5 revised).
- E01-S01: the thin slice asks the model once for scene drafts inside `pipeline.py` (location, characters, actions, prompt, source passage) and fills the other fields by fixed rules; `segment.py` and `enrich.py` stay stubs and take over this work in E03 and E04. New codes `MODEL_OUTPUT_INVALID` and `SCHEMA_VALIDATION_FAILED`.
- E06-S02: guarantee is same machine, model digest, Ollama version, template version and settings; canonical JSON in `determinism.py`; master seed from the request or HMAC-SHA256(`SSA_SEED_SECRET`, job_id); a priming call with the same prompt before every model call (revised: the one-off warm-up did not cover Ollama's prompt cache) (Q-16, Q-17 answered).
- E01-S02: detected non-English text gets its own code `NON_ENGLISH_TEXT` (owner rule: one code per case); offline rule on script share and function words, no dependency (Q-7 answered).
- E03-S03: every object of the request schema forbids unknown fields (`script_document`, `options` and `determinism` were open before), so no field can set scene boundaries.
- E03-S01: the model call moved from `pipeline.py` to `segment.py`; the model proposes scene starts on numbered sentences and code builds contiguous scenes, so coverage never depends on the model. Scenes carry an optional `source_span` (Q-8 answered with the recommended default).
- E03-S02: boundaries kept only for location, character-set or model-named action changes; sluglines always start a scene and decide the location inside their block; a cast change needs a new name; otherwise merged left to right (revised after the PC golden run). tau_loc is exact comparison of normalized labels (the model gives no confidence). Golden test tolerance +/-1 sentence (Q-9 default).
- E02-S03: the pipeline checks full, ordered, single coverage of sentences before building a succeeded response; chunk boundaries and merge order (its I2) are delivered with chunking in E02-S02.
- E02-S02: sentences are cut into fixed chunks of at most 1,500 words, one model call each with global sentence numbers; starts merged in text order so chunk edges create no scene; model context set to 8,192 tokens (`num_ctx`). Supported size is measured by E06-S01 (Q-6 default).
- E05-S02: durations in integer milliseconds: total = words / 2.5 (at least 2 s per scene), shares by words with a 2 s floor, largest remainders, exact sum (Q-13 defaults).
- E04-S01: prompts refined by fixed rules in `enrich.refine_prompt` after durations, no second model call (time budget of E06-S01); word limit by duration band, under 5 s 25 words, under 15 s 40, else 60, minimum 10 (Q-10 default).
- E04-S02: `camera_cues` is an array of three values (shot size, angle, movement) from `vocab.py`, chosen by fixed rules without a model call; a location change counts as a cut, otherwise shot size moves one step and the angle is kept unless a cue word asks (Q-1/Q-18: array).
- E04-S03: style tags derived by cue words from `vocab.py`; request field `input.options.style_tags` (<= 20 unique lowercase tags), merged into every scene and always kept; the final list is sorted by code point (SRS-A UC-04), so 'user tags first' (Q-11 default) is read as precedence, not position; invalid tags get `INVALID_STYLE_TAGS`.
- E05-S03: weight = words x (1 + characters + actions), divided by the script's largest score, 4 decimals, floor 0.0001; schema range (0,1] (Q-14 default).
- E06-S03: the CLI owns the streams: logging to stderr, `redirect_stdout(stderr)` around loading and analysis, argument errors as failed responses; `--help` is the only non-JSON output (not an analysis call). Contract tests for both schemas are `tests/test_request.py` and `tests/test_response.py` (its I3).
- E06-S01: benchmark in a child process (`python -m ssa`), memory = analyzer peak plus the model size reported by Ollama `/api/ps`; 16 GB read as 16,000 MB; first row measured on the reference PC (Q-15 defaults until measured).
- E03-S02 (r3, owner request): optional scene-start vote, `SSA_SAMPLES` odd 1-9; N seeded samples (temperature 0.6, top_k 40, top_p 0.9) per chunk, majority vote in code, no judge call; default 1 = unchanged greedy path. Chosen from PC measurements of golden accuracy and time for N = 1, 3, 5.
