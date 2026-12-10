# Assumptions and questions

**Summary**
- 8 assumptions applied so the work could go on; 18 questions, each with a recommended answer.
- Round 2: Q-1 (error codes) and Q-4 answered; Q-18 added. Output field names (Q-18) are still open.
- Answers go in the last column; the next round applies them everywhere.

## Assumptions
| ID | Assumption | Story | Impact |
|---|---|---|---|
| A-1 | Round 2: request schema and field rules from SRS-A (§7.1, §7.3; the newer SRS has none). Error codes from the newer SRS `.md` §9, extended with one code per validation case, documented in `docs/error-codes.md` (user answer to Q-1). Response field names: SRS-A §7.2 until Q-18 is answered. | all | high |
| A-2 | Synchronous CLI `ssa analyze <file>` prints the response JSON; no HTTP, no job queue; `status` is `succeeded` or `failed`. | E02-S01, E01-S01 | high |
| A-3 | Empty and whitespace-only `text` both give `EMPTY_SCRIPT`, checked before the generic schema error. | E02-S01 | medium |
| A-4 | `script_document` is an object with `text` (§7.1), not a bare string (§11.3). | E02-S01 | medium |
| A-5 | Revised by US-SSA-E01-S03: local LLM is the installed Ollama on loopback (`127.0.0.1:11434`), model `mistral:latest`; non-loopback URLs are refused. | E01-S03 | high |
| A-6 | "No maximum length" = measured, documented supported size, with deterministic internal chunking. | E02-S02 | medium |
| A-7 | Target environment = the development machine. | all | medium |
| A-8 | A failed response echoes `job_id` when it is a string in the request, otherwise `""`; `schema_version` is the response contract version `1.0.0` (revised by US-SSA-E02-S01). | E02-S01 | low |

## Questionnaire
| Q-id | Question | Context | Recommended answer | User's answer |
|---|---|---|---|---|
| Q-1 | Which SRS is normative? | SRS-A (docx) and the newer SRS (.md) differ: output names (`duration_seconds` vs `duration_s`, `refined_visual_prompt` vs `prompt`, `camera_cues` string vs array, `seeds{}` vs `seed`) and error codes (`SSA_INVALID_JSON`, `SSA_EMPTY_SCRIPT` ... vs `INVALID_INPUT`, `UNSUPPORTED_LANGUAGE` ...). The .md has no input schema. | SRS-A for the contract and codes; update the .md to match | Round 2: error codes from the newer .md; create a code for each validation case and document them. |
| Q-2 | Accept the build order that starts with the input contract instead of `priority_weight` order? | E03-S01 (98) needs the contract (91) | Yes | |
| Q-3 | CLI only in v1, or also localhost HTTP? | SRS-B defines `POST /v1/scenes/analyze`; "no network calls" | CLI only in v1 | |
| Q-4 | E02-S01 I3 (same output for inputs that differ only in normalization): check on the normalized request until E01-S01 produces output? | No analysis exists yet | Yes; E06-S02 extends it to the full output | Round 2: as the agent prefers (default taken). |
| Q-5 | Reference hardware: CPU, GPU/VRAM, OS; which model file (name, quantization)? | Needed to pin the LLM runtime build | Your development PC; a 7-8B instruct model in Q4_K_M GGUF | RTX 5070 Ti (Blackwell, 16 GB); Ollama with the installed `mistral:latest`; loopback only (answered with US-SSA-E01-S03). |
| Q-6 | "No maximum length": measured supported size, or truly unlimited? | NFR-001 placeholder 7,500 words | Measured size + deterministic chunking | Recommended default taken (owner asked to finish all stories): deterministic chunking, supported size measured in E06-S01 (US-SSA-E02-S02). |
| Q-7 | English only: reject by `language` option only, or also detect non-English text? Which error code for detected text? | No code in SRS-A; .md has `UNSUPPORTED_LANGUAGE` | Both; use `UNSUPPORTED_LANGUAGE` for both | Both; `UNSUPPORTED_LANGUAGE` for the option and a separate `NON_ENGLISH_TEXT` for detected text, per the one-code-per-case rule (answered with US-SSA-E01-S02). |
| Q-8 | Add optional `source_span` to each scene so coverage can be checked from output? | E03-S01 | Yes | Recommended default taken (owner asked to finish all stories): optional `source_span {first_sentence, last_sentence}` per scene (US-SSA-E03-S01). |
| Q-9 | Boundary tolerance for golden tests: exact or ±1 sentence? | E03-S02 | ±1 sentence | Recommended default taken (owner asked to finish all stories): +/-1 sentence (US-SSA-E03-S02). |
| Q-10 | "Prompts tied to duration": how? | E04-S01 | Prompt length band scales with duration band |Recommended default taken (owner asked to finish all stories): word limit by duration band, under 5 s 25, under 15 s 40, else 60 (US-SSA-E04-S01). |
| Q-11 | User-supplied style tags: request field and rule (replace, merge, allowed values)? | Q D3 says user may give tags; §7.1 has no field | Add `input.options.style_tags`; merge, user tags first |Recommended default taken (owner asked to finish all stories): `input.options.style_tags`, merged into every scene; user tags always kept, list sorted by code point (US-SSA-E04-S03). |
| Q-12 | Image engine input schema available, or use a stub? | E05-S01 criterion | Stub until the engine exists | img-engine exists (chripara/img-engine): contract test against its GenerateRequest schema (answered with US-SSA-E05-S01). |
| Q-13 | Duration model constants: words per second and D_MIN? | §8.4 | 2.5 words/s, D_MIN 2 s | Recommended default taken (owner asked to finish all stories): 2.5 words/s, D_MIN 2 s (US-SSA-E05-S02). |
| Q-14 | Meaning and scale of `priority_weight`? | E05-S03 | Importance in (0,1] |Recommended default taken (owner asked to finish all stories): importance in (0,1], rule in `weights.py` (US-SSA-E05-S03). |
| Q-15 | Benchmark thresholds T_PROC and T_MEM? | E06-S01 | 300 s, 16 GB until measured | Measured on the reference PC (US-SSA-E06-S01): 297.3 s, 5661.6 MB; defaults kept. |
| Q-16 | Determinism scope: same machine only, or across machines/GPUs? | E06-S02. Evidence from US-SSA-E01-S03 on the PC: with temperature 0 and top_k 1, mistral:latest repeats its output exactly, and a different seed gives the same output, so the seed alone does not vary results. From US-SSA-E01-S01: the first answer after a cold model load differed from the next one (reproduced after `ollama stop`); with the model loaded, 6 of 6 runs were identical. E06-S02 must handle this (for example a warm-up call) | Same machine, model file, runtime and settings | Same machine, model digest, Ollama version, template version and settings; one warm-up call against the cold-start difference (answered with US-SSA-E06-S02). |
| Q-17 | Seed when the request has none: derive with `SSA_SEED_SECRET` (§9.1) or require a seed? | E06-S02 | Derive; secret is config, never logged | Derive with HMAC-SHA256(`SSA_SEED_SECRET`, job_id); without seed and secret the run fails with `DETERMINISM_CONFIG_INVALID` (answered with US-SSA-E06-S02). |
| Q-18 | Response field names: SRS-A §7.2 (`duration_seconds`, `refined_visual_prompt`, `camera_cues` string, `seeds{}`) or the newer .md §7 (`duration_s`, `prompt`, `camera_cues[]`, `seed`)? | Q-1 was answered for error codes only; needed by E05-S01 | Newer .md, consistent with the error-code answer | Newer .md; controlnet, lora, keyframes as one JSON object each (answered with US-SSA-E05-S01). |
