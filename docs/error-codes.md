# Error codes

Every failed response has `status: "failed"` and `error: {code, message}`. The `message` starts with the JSON Pointer of the field at fault (`/` for the whole document). One error is reported per request: when several apply, the first in the priority column wins, ties broken by JSON Pointer. Style: the newer SRS §9 codes, extended with one code per validation case (decision Q-1, round 2). Codes live in `src/ssa/errors.py`.

## Request validation (US-SSA-E02-S01), exit code 2
| Priority | Code | When | Example | Client action |
|---|---|---|---|---|
| - | `INVALID_JSON` | the file is not UTF-8 or not valid JSON | `{"job_id": ` | send a valid UTF-8 JSON document |
| 1 | `MISSING_FIELD` | a required field is missing (`schema_version`, `job_id`, `request_type`, `input`, `input.script_document`, `input.script_document.text`) | no `request_type` -> `/request_type: required field is missing` | add the field |
| 2 | `UNKNOWN_FIELD` | a field that the contract does not allow, at any level (`input`, `script_document`, `options`, `determinism`; US-SSA-E03-S03) | `input.scene_boundaries` -> `/input/scene_boundaries: field is not allowed` | remove the field |
| 3 | `INVALID_SCHEMA_VERSION` | `schema_version` is not `1.0.<n>` | `"2.0.0"` | use a 1.0.x contract version |
| 4 | `INVALID_REQUEST_TYPE` | `request_type` is not `analyze_script` | `"segment_script"` | use `analyze_script` |
| 5 | `INVALID_JOB_ID` | `job_id` is not a string of 8-64 characters from `A-Z a-z 0-9 _ -` | `"abc"`, `"job 0001"`, `"job-ü-0001"` | fix the id |
| 6 | `EMPTY_SCRIPT` | `text` is empty or only whitespace (any Unicode whitespace) | `"  \n\t"` | provide script text |
| 7 | `UNSUPPORTED_LANGUAGE` | `input.options.language` is not `en` | `"el"` | send English scripts with `en` |
| 8 | `INVALID_STYLE_TAGS` | `input.options.style_tags` is not an array of at most 20 unique tags of 1-40 characters from `a-z 0-9`, space and `-`, starting with a letter or digit (US-SSA-E04-S03) | `["Noir"]`, `["noir", "noir"]` | send lowercase unique tags |
| 9 | `INVALID_INPUT` | any other violation: wrong type (root not an object, `text` not a string, `seed` not an integer), unreadable file | `"seed": "abc"` | fix the field named in the message |
| after schema | `NON_ENGLISH_TEXT` | the request is valid but the normalized text is not English (US-SSA-E01-S02; rule in `src/ssa/language.py`) | a Spanish script | send an English script |

## Analysis, exit code 1
| Code | When | Client action |
|---|---|---|
| `INTERNAL_ERROR` | an unexpected failure during analysis | report it with the `job_id` |

## Configuration and local model (US-SSA-E01-S03), exit code 1
| Code | When | Client action |
|---|---|---|
| `MODEL_NOT_CONFIGURED` | `SSA_MODEL_ID` is not set | set it to an installed Ollama model, e.g. `mistral:latest` |
| `REMOTE_LLM_NOT_ALLOWED` | `SSA_OLLAMA_URL` is not http(s) on a loopback host (`127.0.0.0/8`, `::1`, `localhost`) | point it to the local Ollama |
| `INVALID_CONFIG` | `SSA_LLM_TIMEOUT_S` is not a positive number | fix the value |
| `MODEL_NOT_FOUND` | the local runtime answers 404 for the model | `ollama pull <model>` or change `SSA_MODEL_ID` |
| `MODEL_INFERENCE_FAILED` | runtime not reachable, timeout, HTTP error, or the answer is not JSON | start Ollama; retry; check the GPU |

## Analysis (US-SSA-E01-S01), exit code 1
| Code | When | Client action |
|---|---|---|
| `MODEL_OUTPUT_INVALID` | the local model's answer has no scene list in the expected shape, or a scene with no content | retry; try another model; report the script |
| `SCHEMA_VALIDATION_FAILED` | the response the analyzer built breaks `response.schema.json`; it is never printed (NFR-005) | report it with the `job_id`; this is a defect |

## Segmentation (US-SSA-E03-S01), exit code 1
| Code | When | Client action |
|---|---|---|
| `SEGMENTATION_FAILED` | the normalized text has no sentence to assign (for example only punctuation), or the scenes would not cover every sentence exactly once (US-SSA-E02-S03: no partial result) | send a script with text; otherwise report it with the `job_id` |

## Durations (US-SSA-E05-S02), exit code 1
| Code | When | Client action |
|---|---|---|
| `DURATION_RECONCILE_FAILED` | durations cannot be split (no scenes, or a negative word count); a defect | report it with the `job_id` |

## Determinism (US-SSA-E06-S02), exit code 1
| Code | When | Client action |
|---|---|---|
| `DETERMINISM_CONFIG_INVALID` | the request has no `determinism.seed` and `SSA_SEED_SECRET` is missing or shorter than 16 characters | send a seed, or set the secret |

## Prompts (US-SSA-E04-S01), exit code 1
| Code | When | Client action |
|---|---|---|
| `PROMPT_GENERATION_FAILED` | a scene has no prompt, location, action or script text to build a prompt from; a defect | report it with the `job_id` |

## Camera (US-SSA-E04-S02), exit code 1
| Code | When | Client action |
|---|---|---|
| `CAMERA_CONTINUITY_FAILED` | the chosen camera cues use a value outside the vocabulary or break a continuity rule (shot jump or unasked angle change at the same location); a defect | report it with the `job_id` |

Later stories add their codes here (style tags).
