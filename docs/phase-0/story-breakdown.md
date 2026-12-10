# Story breakdown

**Summary**
- 20 stories in 7 epics: 18 for v1, 2 deferred (E07). Every v1 criterion is restated as a concrete change; thin criteria are completed with inferred ones (marked *inf*).
- Sources: `stories/EPICS_AND_STORIES.md` (stories), SRS-A (normative contract, see A-1/Q-1), the newer SRS summary, and the requirements review (`docs/sources/requirements-review.md`) whose proposed criteria are used as the inferred criteria.
- Today the repository holds only a licence, so every "Today" is "nothing" unless an earlier story in the build order creates it.

Legend: Criteria `C` = stated, `I` = inferred. Files are paths under `src/ssa/` unless stated. Questions refer to `assumptions-and-questions.md`.

## E02 Inputs

### US-SSA-E02-S01 JSON input contract
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps / suspicious |
|---|---|---|---|---|
| The CLI reads one request file, checks it against the SRS-A request schema and field rules, normalizes the script text, and either hands a typed request on or returns a failed response with an error code. | C1 Schema tests. I1 A valid request (fixture) is accepted. I2 Missing required field, extra field, wrong `request_type`, `job_id` outside 8-64 chars or charset, empty or whitespace-only text: each rejected with its own error code (round 2: one code per case, documented in `docs/error-codes.md`). I3 Text is normalized (NFC, Unix newlines, trailing whitespace per line) before processing; inputs differing only in these give the same result. | request schema -> `schemas/request.schema.json`; loading + validation + normalization -> `request.py`; normalization function -> `text.py`; error type and codes -> `errors.py`; code table -> `docs/error-codes.md`; CLI entry -> `cli.py`; fixtures -> `tests/fixtures/requests/` | A-1 (round 2: SRS-A schema, .md-style codes per case); A-2 sync CLI; A-3 empty and whitespace-only text both give `EMPTY_SCRIPT`; A-4 `script_document` is an object (§7.1), not a string (§11.3) | Before E01-S01 there is no analysis output, so I3 is checked on the normalized request (Q-4). `options` sits inside `input` in §7.1 but §7.3 writes `options.language`: read as `input.options`. |

Restatement (I2, the part with most readings):
- Written: "Schema tests." Today: nothing. After: `ssa analyze req.json` prints `{"error":{"code":"MISSING_FIELD","message":"/request_type: ..."},"job_id":"job-0001","schema_version":"1.0.0","status":"failed"}` for a request missing `request_type`, and exit code 2. Change: added. Example: `job_id` = `"abc"` (3 chars) -> `INVALID_JOB_ID`; text `"   \n"` -> `EMPTY_SCRIPT`. Readings: resolved in round 2 (Q-1: newer .md codes, one per case).

### US-SSA-E02-S02 Long scripts supported
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| A multi-minute script is analysed in one run without crash or truncation. | C1 Stress test passes. I1 7,500-word script completes with `succeeded`, every sentence assigned. I2 2x that size succeeds or fails with a clear code, never a partial result. | deterministic internal chunking if the model context is exceeded -> `segment.py`; long fixture -> `tests/fixtures/scripts/long-7500.txt`; stress test -> `tests/test_long_scripts.py` | A-6 supported size is measured and documented | "No maximum length" vs a sized target (Q-6). |

### US-SSA-E02-S03 Single full pass
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| One request returns the full scene list; the client never splits or merges. | C1 One request yields full segmentation. I1 Whole script in, full list out. I2 Internal chunks have deterministic boundaries and merge order. I3 `succeeded` only with the complete list, otherwise `failed`. | merge rule -> `segment.py`; status rule -> `pipeline.py`; test -> `tests/test_pipeline.py` | "One request" = one client call (Q B3) | none |

## E01 Purpose and environment

### US-SSA-E01-S01 Scene list + prompts (thin end-to-end slice)
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| First run that produces a schema-valid response with at least one filled scene from a real script. | C1 JSON validates against schema. I1 Output validates against the SRS-A §7.2 response schema. I2 For `ref-01`, `scenes` >= 1 and every required field is filled. I3 ControlNet and LoRA hints present (possibly empty). | pipeline -> `pipeline.py`; response building + validation gate (NFR-005) -> `response.py`; response schema -> `schemas/response.schema.json`; CLI wiring -> `cli.py` | Overlap with E05-S01 resolved by wording: this is the slice, E05-S01 completes shapes | Whole product in one line; E04/E05 deepen fields. |

### US-SSA-E01-S02 English only
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| Non-English requests and texts are refused with a structured error. | C1 Non-English rejected. I1 `options.language` other than `en` rejected (schema enum, `UNSUPPORTED_LANGUAGE`). I2 Text detected as non-English rejected with a dedicated code. I3 English with foreign names or a short quote accepted. | detector -> `language.py`; call from `request.py` | Detector must be offline and deterministic | Code for I2 open (Q-7); `UNSUPPORTED_LANGUAGE` exists in the newer SRS. I1 is already enforced by E02-S01's schema. |

### US-SSA-E01-S03 Local LLM only
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| The model runs in-process from a local file; nothing leaves the machine. | C1 Network calls absent. I1 No non-loopback connection during a full analysis (socket guard test). I2 Model loaded from configured local path. I3 Analysis succeeds with network disabled. | model adapter -> `llm.py`; settings -> `config.py`; test -> `tests/test_network_isolation.py` | A-5 llama.cpp (GGUF) runtime in-process | GPU and model file unknown (Q-5). |

## E03 Segmentation

### US-SSA-E03-S01 Variable scene count
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| Every sentence belongs to exactly one scene; no cap on scene count. | C1 Every sentence assigned. I1 Contiguous scenes in text order cover all sentences. I2 No hard cap. I3 `scene_order` unique ascending from 0. | sentence splitter -> `text.py`; segmentation -> `segment.py`; tests -> `tests/test_segment.py` | Source span needed to check from output (Q-8) | none |

### US-SSA-E03-S02 Scenery-based boundaries
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| A new scene starts on location, character-set or action-context change (SRS-A §8.1-8.3). | C1 Golden script tests. I1 >= 5 annotated scripts, one per trigger plus one no-change. I2 Detected boundaries match annotations (tolerance to agree). I3 No split without a change. | extraction prompt + boundary rule -> `segment.py`; annotated fixtures -> `tests/fixtures/scripts/annotated/` | τ_loc is a constant in release notes | Tolerance not given (Q-9). |

### US-SSA-E03-S03 No manual overrides in v1
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| No input can set or edit boundaries. | C1 No manual edit hooks. I1 Request with a boundary field rejected (`additionalProperties: false`). I2 Only documented inputs influence output. | test only -> `tests/test_request.py` (schema already enforces it after E02-S01) | User style tags are not an override | Mostly verified by E02-S01's schema; story adds the explicit test. |

## E04 Prompt refinement

### US-SSA-E04-S01 Clarity over density
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| Each scene prompt is short, clear, states subject, setting, action. | C1 Prompt length bounds. I1 10-60 words (to confirm). I2 No repeated descriptor. I3 Subject, setting, action present. | `enrich.py` (`refine_prompt`) | Bounds 10-60 words | "Tied to duration" undefined (Q-10). |

### US-SSA-E04-S02 Camera direction
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| Each scene names shot type and angle; consecutive scenes do not contradict without a cut. | C1 Camera cues non-empty strings. I1 Fixed vocabulary. I2 Continuity rule table. I3 Priority order documented and tested. I4 `SSA_CAMERA_CONTINUITY_FAILED`. | `enrich.py` (`choose_camera`), vocabulary -> `vocab.py` | SRS-A: `camera_cues` is a string; newer SRS: array (Q-1) | none |

### US-SSA-E04-S03 Style tags per scene
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| Every scene gets >= 1 sorted style tag; user tags handled by a rule. | C1 Tags array present. I1 >= 1 tag, sorted by code point. I2 Documented vocabulary. I3 User tags per rule. | `enrich.py` (`style_tags`), vocabulary -> `vocab.py` | none | User tags need a request field not in §7.1 (Q-11). |

## E05 Output schema

### US-SSA-E05-S01 Schema fields
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| The response schema defines the exact shape of every scene field. | C1 Integration test with Image engine. I1 Every field shape defined. I2 Contract test against the Image engine's input schema or a stub. I3 Minimal pipeline path when the engine exists. | `schemas/response.schema.json`; stub of Image engine schema -> `tests/fixtures/contracts/img-input.schema.json`; test -> `tests/test_response_contract.py` | Image engine not available: stub (Q-12) | Field shapes for controlnet/lora/keyframes open. |

### US-SSA-E05-S02 Durations
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| Each scene gets a positive duration proportional to its text; the sum equals the proposed total. | C1 Sum consistency. I1 Each > 0 and >= D_MIN. I2 Sum within ε = 1e-6. I3 Proportional to token count (§8.4). I4 `SSA_DURATION_RECONCILE_FAILED`. | `durations.py` | Words-per-second rate and D_MIN are constants (Q-13) | none |

### US-SSA-E05-S03 Priority weights
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| Each scene gets an importance weight for downstream engines. | C1 Weights in (0,1] or documented scale. I1 (0,1]. I2 Rule documented and tested on an obvious fixture. | `weights.py` | Meaning = importance for the story | Meaning and consumer undefined (Q-14). |

## E06 Non-functional

### US-SSA-E06-S01 Efficiency
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| Long scripts finish in a usable time on known hardware. | C1 Benchmark on reference HW. I1 Hardware written down. I2 7,500 words <= T_PROC (300 s). I3 Peak memory <= 16 GB. I4 Recorded per release. | `tools/benchmark.py`, `docs/benchmarks.md` | Dev PC is reference | Thresholds placeholders (Q-15). |

### US-SSA-E06-S02 Determinism
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| Same request, model, template and machine give byte-identical JSON. | C1 Hash tests. I1 SHA-256 of canonical output identical over 10 runs. I2 Canonical JSON defined. I3 Golden hash test. I4 `SSA_DETERMINISM_CONFIG_INVALID`. | seed derivation + canonical JSON -> `determinism.py`; tests -> `tests/test_determinism.py` | Same machine only (Q-16) | Seed derivation needs an application secret (§9.1, Q-17). |

### US-SSA-E06-S03 JSON-only I/O
| Understanding | Criteria | Work pieces -> files | Assumptions | Gaps |
|---|---|---|---|---|
| Only the request JSON is a functional input and only the response JSON a functional output. | C1 Contract tests only. I1 Single input/output. I2 Logs never change or feed the result. I3 Contract tests for both schemas. | `cli.py` (stdout only carries JSON; logs to stderr), `tests/test_cli.py` | Logs are allowed side output | "Contract tests only" reworded as I3. |

## E07 Future extensions (deferred)
US-SSA-E07-S01 Thumbnail prompts and US-SSA-E07-S02 Script rewriting: status `deferred`; no code, no stub, no guide.
