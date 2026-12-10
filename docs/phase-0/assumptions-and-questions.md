# Assumptions and questions

**Summary**
- 8 assumptions applied so the work could go on; 17 questions, each with a recommended answer.
- Q-1 (which SRS is normative) affects the contract of the first story; answer it first.
- Answers go in the last column; the next round applies them everywhere.

## Assumptions
| ID | Assumption | Story | Impact |
|---|---|---|---|
| A-1 | SRS-A (`SRS_Semantic_Scene_Analyzer.docx`) is the normative contract: request schema §7.1, field rules §7.3, response schema §7.2, error codes §10. The newer SRS `.md` is a summary; where field names or codes differ, SRS-A wins. | all | high |
| A-2 | Synchronous CLI `ssa analyze <file>` prints the response JSON; no HTTP, no job queue; `status` is `succeeded` or `failed`. | E02-S01, E01-S01 | high |
| A-3 | Empty and whitespace-only `text` both give `SSA_EMPTY_SCRIPT` (§10), checked before the generic schema error. | E02-S01 | medium |
| A-4 | `script_document` is an object with `text` (§7.1), not a bare string (§11.3). | E02-S01 | medium |
| A-5 | Local LLM runs in-process through llama.cpp (GGUF). | E01-S03 | high |
| A-6 | "No maximum length" = measured, documented supported size, with deterministic internal chunking. | E02-S02 | medium |
| A-7 | Target environment = the development machine. | all | medium |
| A-8 | A failed response for a rejected request still echoes `schema_version` and `job_id` when they could be read, otherwise `"1.0.0"` and `""`. | E02-S01 | low |

## Questionnaire
| Q-id | Question | Context | Recommended answer | User's answer |
|---|---|---|---|---|
| Q-1 | Which SRS is normative? | SRS-A (docx) and the newer SRS (.md) differ: output names (`duration_seconds` vs `duration_s`, `refined_visual_prompt` vs `prompt`, `camera_cues` string vs array, `seeds{}` vs `seed`) and error codes (`SSA_INVALID_JSON`, `SSA_EMPTY_SCRIPT` ... vs `INVALID_INPUT`, `UNSUPPORTED_LANGUAGE` ...). The .md has no input schema. | SRS-A for the contract and codes; update the .md to match | |
| Q-2 | Accept the build order that starts with the input contract instead of `priority_weight` order? | E03-S01 (98) needs the contract (91) | Yes | |
| Q-3 | CLI only in v1, or also localhost HTTP? | SRS-B defines `POST /v1/scenes/analyze`; "no network calls" | CLI only in v1 | |
| Q-4 | E02-S01 I3 (same output for inputs that differ only in normalization): check on the normalized request until E01-S01 produces output? | No analysis exists yet | Yes; E06-S02 extends it to the full output | |
| Q-5 | Reference hardware: CPU, GPU/VRAM, OS; which model file (name, quantization)? | Needed to pin the LLM runtime build | Your development PC; a 7-8B instruct model in Q4_K_M GGUF | |
| Q-6 | "No maximum length": measured supported size, or truly unlimited? | NFR-001 placeholder 7,500 words | Measured size + deterministic chunking | |
| Q-7 | English only: reject by `language` option only, or also detect non-English text? Which error code for detected text? | No code in SRS-A; .md has `UNSUPPORTED_LANGUAGE` | Both; add `SSA_UNSUPPORTED_LANGUAGE` | |
| Q-8 | Add optional `source_span` to each scene so coverage can be checked from output? | E03-S01 | Yes | |
| Q-9 | Boundary tolerance for golden tests: exact or ±1 sentence? | E03-S02 | ±1 sentence | |
| Q-10 | "Prompts tied to duration": how? | E04-S01 | Prompt length band scales with duration band | |
| Q-11 | User-supplied style tags: request field and rule (replace, merge, allowed values)? | Q D3 says user may give tags; §7.1 has no field | Add `input.options.style_tags`; merge, user tags first | |
| Q-12 | Image engine input schema available, or use a stub? | E05-S01 criterion | Stub until the engine exists | |
| Q-13 | Duration model constants: words per second and D_MIN? | §8.4 | 2.5 words/s, D_MIN 2 s | |
| Q-14 | Meaning and scale of `priority_weight`? | E05-S03 | Importance in (0,1] | |
| Q-15 | Benchmark thresholds T_PROC and T_MEM? | E06-S01 | 300 s, 16 GB until measured | |
| Q-16 | Determinism scope: same machine only, or across machines/GPUs? | E06-S02 | Same machine, model file, runtime and settings | |
| Q-17 | Seed when the request has none: derive with `SSA_SEED_SECRET` (§9.1) or require a seed? | E06-S02 | Derive; secret is config, never logged | |
