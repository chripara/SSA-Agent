# Changelog

All notable changes are listed here (Keep a Changelog style).

## Unreleased

### Fixed
- Prompts no longer start with a name in front of an action that already names a character ("Tomas Nadia coils ...").
- US-SSA-E06-S02 (second run): repeat runs could differ because Ollama answers a repeated prompt from its cache; every model call is now preceded by a priming call with the same prompt (`num_predict` 1), replacing the one-off warm-up.

### Added
- Experiment: scene-start vote. With `SSA_SAMPLES=N` (odd, 1-9) each chunk is answered N times with seeded bounded sampling and a start is kept when most answers propose it; runs still repeat. Default 1 keeps the single greedy call.
- US-SSA-E06-S01: `tools/benchmark.py` measures one analysis of the 7,500-word fixture (wall time, analyzer peak memory, model memory in Ollama, hardware) against T_PROC 300 s and T_MEM 16 GB; results per release in `docs/benchmarks.md`.
- US-SSA-E06-S03: JSON-only I/O: stdout carries only the response line; logs and any printed text go to stderr; wrong command-line arguments answer with a failed response (`INVALID_INPUT`, exit 2); `python -m ssa` works like `ssa`.
- US-SSA-E05-S03: priority weights: importance in (0,1] from words, characters and actions, normalized to the most important scene (1.0); the response schema enforces the range.
- US-SSA-E04-S03: every scene has at least one style tag (`cinematic` plus time of day, interior/exterior and weather from the scene text), sorted by code point; optional request field `input.options.style_tags` added to every scene; `INVALID_STYLE_TAGS`.
- US-SSA-E04-S02: camera cues per scene (shot size, angle, movement) from a fixed vocabulary by documented rules; same-location scenes move one shot size at a time and keep their angle unless the text asks; `CAMERA_CONTINUITY_FAILED`.
- US-SSA-E04-S01: clear prompts by fixed rules (no extra model call): repeats removed, subject, action and setting present, 10 words up to a duration-band limit (25/40/60 words), at most 600 characters; `PROMPT_GENERATION_FAILED`.
- US-SSA-E05-S02: durations proportional to words with a 2 s floor, summing exactly to the proposed total (integer milliseconds); `DURATION_RECONCILE_FAILED`.
- US-SSA-E02-S02: long scripts: fixed sentence chunks of at most 1,500 words, one model call each, merged in text order; model context 8,192 tokens; 7,500-word fixture and generator `tools/make_long_script.py`.
- US-SSA-E02-S03: one request returns the full scene list; a response is `succeeded` only when the scenes cover every sentence exactly once, otherwise `SEGMENTATION_FAILED`.
- US-SSA-E03-S02: scenery-based boundaries (location, character set, action change; sluglines always start a scene; no split without a change); five annotated scripts and an opt-in golden test. Release note: tau_loc = exact match of normalized location labels, and inside a slugline block the slugline decides the location; a cast change needs a new name (omitted names are not exits); prompt template `segment-v2`.
- US-SSA-E03-S01: fixed sentence splitter; the model proposes scene starts and the code builds contiguous scenes, so every sentence is in exactly one scene with no cap; scenes report `source_span`; `SEGMENTATION_FAILED` for text without sentences.
- US-SSA-E03-S03: no request field can set scene boundaries; unknown fields are now refused at every level of the request (`UNKNOWN_FIELD`).
- US-SSA-E01-S02: non-English script text is rejected with `NON_ENGLISH_TEXT` (offline rule: script share and function words); English with foreign names or a short quote passes.
- US-SSA-E06-S02: determinism: canonical JSON and output hash, master seed from the request or HMAC of the job id with `SSA_SEED_SECRET` (`DETERMINISM_CONFIG_INVALID` when neither exists), versioned prompt template in the logs, one warm-up model call against the cold-start difference.
- US-SSA-E01-S01: first end-to-end analysis: `ssa analyze` asks the local model for scenes once and prints a schema-valid succeeded response; the response is validated before printing (`SCHEMA_VALIDATION_FAILED`), unusable model answers give `MODEL_OUTPUT_INVALID`.
- US-SSA-E01-S03: local model adapter for Ollama on loopback (seeded, JSON output, proxies ignored); settings refuse non-loopback runtimes.
- US-SSA-E05-S01: response schema with every scene field defined (newer SRS names; controlnet, lora and keyframes as objects) and a contract test against img-engine's `GenerateRequest`.
- US-SSA-E02-S01: `ssa analyze` validates the JSON request (SRS-A contract), normalizes the script text, and answers invalid requests with a failed response and one error code per case (`docs/error-codes.md`).
- Phase 0: project plan, skeleton with guide blocks, and test stubs; no behaviour implemented yet.
