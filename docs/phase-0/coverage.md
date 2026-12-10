# Coverage

**Summary**
- Every v1 criterion (stated and inferred) maps to a file and a test stub; every skeleton file maps to at least one story.
- Restated "after" states are in `story-breakdown.md`; the first story's examples are repeated here.
- Unmapped: E07 (deferred, by design).

## Criterion -> work piece -> file
| Story | Criterion | Work piece | File | Test stub |
|---|---|---|---|---|
| E02-S01 | C1, I1 valid request accepted | load + validate | `request.py`, `schemas/request.schema.json` | `tests/test_request.py::test_accepts_valid_request` |
| E02-S01 | I2 rejections with codes | validation + error mapping | `request.py`, `errors.py`, `response.py`, `cli.py` | `tests/test_request.py::test_rejects_invalid_request`, `tests/test_cli.py::test_failed_response_for_invalid_request` |
| E02-S01 | I3 normalization | `normalize_text` | `text.py` | `tests/test_text.py::test_normalizes_text` |
| E01-S01 | C1, I1-I3 | pipeline, response | `pipeline.py`, `response.py`, `schemas/response.schema.json` | `tests/test_pipeline.py` |
| E01-S02 | C1, I1-I3 | detection | `language.py`, `request.py` | `tests/test_language.py` |
| E01-S03 | C1, I1-I3 | adapter, socket guard | `llm.py`, `config.py` | `tests/test_network_isolation.py` |
| E02-S02 | C1, I1-I2 | chunking | `segment.py` | `tests/test_long_scripts.py` |
| E02-S03 | C1, I1-I3 | merge, status | `segment.py`, `pipeline.py` | `tests/test_pipeline.py` |
| E03-S01 | C1, I1-I3 | splitter, segmentation | `text.py`, `segment.py` | `tests/test_segment.py` |
| E03-S02 | C1, I1-I3 | boundary rule | `segment.py` | `tests/test_segment.py` |
| E03-S03 | C1, I1-I2 | schema test | `schemas/request.schema.json` | `tests/test_request.py::test_rejects_boundary_override_field` |
| E04-S01..S03 | C1, I1-I4 | enrich | `enrich.py`, `vocab.py` | `tests/test_enrich.py` |
| E05-S01 | C1, I1-I3 | response schema | `schemas/response.schema.json` | `tests/test_response.py` |
| E05-S02 | C1, I1-I4 | durations | `durations.py` | `tests/test_durations.py` |
| E05-S03 | C1, I1-I2 | weights | `weights.py` | `tests/test_weights.py` |
| E06-S01 | C1, I1-I4 | benchmark | `tools/benchmark.py` | manual run, recorded |
| E06-S02 | C1, I1-I4 | seeds, canonical JSON | `determinism.py` | `tests/test_determinism.py` |
| E06-S03 | C1, I1-I3 | stdout only JSON | `cli.py` | `tests/test_cli.py` |

## First story: restated "after" with examples
- Valid fixture `tests/fixtures/requests/valid-minimal.json` -> accepted; `Request.text` normalized.
- `job_id: "abc"` -> `failed`, `SSA_INVALID_JSON`, exit 2.
- `text: "  \n\t"` -> `failed`, `SSA_EMPTY_SCRIPT`, exit 2.
- `"Café \r\nline  "` and `"Café\nline"` -> same normalized text.

## File -> story
All skeleton files are listed with their stories in the manifest (`architecture.md`). None is unmapped.

## Unmapped
- E07-S01, E07-S02: deferred, no files.
