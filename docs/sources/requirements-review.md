# Semantic Scene Analyzer: document review (stories vs SRS vs questionnaire)

Scope: review of the requirement documents only, not of any skill.
Sources compared:
- **Q**: the questionnaire with the owner's answers (`SRS_Questionnaire_Semantic_Scene_Analyzer.txt` / `.docx`, identical content).
- **SRS-A**: `SRS_Semantic_Scene_Analyzer.docx` (detailed SRS: use cases, FR/NFR, normative JSON Schema, algorithm §8, determinism §9, error codes §10).
- **SRS-B**: `SRS_Questionnaire_Semantic_Scene_Analyzer - IEEE 29148 SRS.docx` (REQ-001..022, HTTP API, its own contract and error codes).
- **ES**: `EPICS_AND_STORIES.md` (7 epics, 20 stories).

Rule followed: every suggestion below is a **clarification or improvement** that keeps all functionality. Anything that could change what the system does is in the separate list **"Needs your decision"** (section 5).

## 1. Summary

- The stories cover every questionnaire answer, so nothing the owner asked for is missing at the level of intent.
- The stories are much thinner than SRS-A. Most acceptance criteria are one short phrase; 12 of the 18 v1 stories have a criterion that cannot be checked as written (no number, no definition, or a negative statement).
- SRS-A already contains most of the precision the stories lack (schema, error codes, ε, seed policy, duration model, normalization). The biggest quick win is to **link each story to its SRS-A requirement and copy the measurable rule into the criteria**.
- SRS-A and SRS-B **contradict each other** on the interface (field names, endpoint, status values, error codes). The stories do not say which one wins. This must be settled first (D-1).
- Six stories are really **constraints** that apply to the whole system (English only, local only, single pass, no manual overrides, determinism, JSON-only). They are fine to keep as stories, but their criteria should be written as checks that every later story must keep passing.
- Two field names collide: the planning field `priority_weight` (backlog order) and the output field `priority_weight` (per scene, E05-S03).

## 2. Coherence between the documents

### 2.1 Traceability (questionnaire answer -> story -> SRS)

| Questionnaire answer | Story | SRS-A | SRS-B | Coherent? |
|---|---|---|---|---|
| A1 split text into scenes, prompts, styles, ControlNet, seeds, LoRA | E01-S01 | FR-001, FR-002, FR-006, §7.2 | REQ-004 | Yes |
| A2 English only | E01-S02 | FR-001 input, §7.1 `language: en` | REQ-005, §2.3 | Partly: "reject non-English" is only in ES (see 2.3) |
| A3/A4 local LLM only, no remote | E01-S03 | NFR-006 | REQ-006/007 | Partly: SRS-B uses HTTP on localhost (see C-3) |
| B1 JSON input | E02-S01 | §7.1, §11.3 | REQ-008, §3.1 | Conflict between SRS-A and SRS-B shapes (C-1) |
| B2 no maximum length, whole script for a few minutes of video | E02-S02 | NFR-001 (≤ 7500 words placeholder) | REQ-009 | Tension: "no max" vs a sized target (D-4) |
| B3 no batch, whole script in one go | E02-S03 | UC-01 (internal chunking allowed if deterministic) | REQ-010 | Coherent once "one request" is defined (see E02-S03) |
| C1 as many scenes as needed; "give only scene duration" | E03-S01, E05-S02 | FR-001, FR-003 | REQ-011 | The phrase "only scene duration" is not reflected anywhere (D-6) |
| C2 scenery-based: location to characters | E03-S02 | FR-001, §8.1–8.3 | REQ-012 | Yes; SRS-A adds "action context" as a third trigger, ES has it too |
| C3 no manual overrides | E03-S03 | not stated as a requirement | REQ-013 | Yes |
| D1 prompts clear about content and duration, not "visually dense" | E04-S01 | FR-002 ("visually actionable") | REQ-014 (garbled, see C-6) | Partly: "tied to duration" has no rule anywhere |
| D2 camera and motion with continuity | E04-S02 | FR-005, §8.5 | REQ-015 | Story criterion ignores continuity |
| D3 style tags per scene, generated **or given by the user** | E04-S03 | FR-004, UC-02 (user tags "if binding extended") | REQ-016, `style_context` input | **User-supplied tags missing from ES** (G-1) |
| E1 schema fields | E05-S01 | §7.2 | §3.1 | SRS-A and SRS-B field names differ (C-1) |
| E2 per-scene and total duration | E05-S02 | FR-003, §8.4 | `global_plan.total_duration_sec` | Yes |
| E3 priority/weight per scene "so it knows how to decide" | E05-S03 | §7.2 `priority_weight: number` | `priority_weight` | Meaning and consumer undefined everywhere (D-5) |
| F1 efficiency | E06-S01 | NFR-001, NFR-002 | — | Thresholds are placeholders |
| F2 100% deterministic | E06-S02 | NFR-003, §9 | §3.2 | Yes, but the conditions are only in SRS-A §9 (see E06-S02) |
| F3 JSON in, JSON out | E06-S03 | §11.1 | REQ-022 | Tension with logging and artifact store (C-4) |
| G1/G2 thumbnails, rewriting: answer "-" | E07-S01/S02 | — | — | ES turns "no answer" into deferred stories; fine, keep as deferred |

### 2.2 Contradictions between documents

- **C-1 Two different interface contracts.** SRS-A: `schema_version`, `job_id`, `request_type: analyze_script`, `input.script_document.text`, `options.determinism.seed`, `options.language`; response `status: queued|running|succeeded|failed`, `output.scenes[]` with `scene_id`, `scene_order`, `refined_visual_prompt`, `style_tags`, `camera_cues`, `seeds{strategy,value}`. SRS-B: `POST /v1/scenes/analyze`, `request_id`, `script{text, constraints, desired_duration}`, `style_context`; response `status: success|failed`, `global_plan{total_duration_sec, style_policy, pacing_policy}`, scenes with `id`, `duration_sec`, `style_cues`, `seed` (single), `warnings[]`. Error codes: SRS-A `SSA_INVALID_JSON` etc., SRS-B `SSA-4001/5001/5002`, and SRS-A §11.5 itself gives a third style (`INVALID_INPUT`). Even inside SRS-A, §11.3 says `script_document` is "object|string" while §7.1 requires an object. -> **D-1**.
- **C-2 Sync vs async.** SRS-A has a job state machine (queued, running, cancelled) and async statuses; SRS-B and §15.2 return the result in one call (`200 succeeded`). E02-S03 "one request yields full segmentation" fits the sync reading. -> **D-2**.
- **C-3 "No network calls" vs an HTTP API.** NFR-006 and E01-S03 say no network calls; SRS-B exposes HTTP over localhost/private network; a local LLM runtime is often itself a localhost HTTP server. Clarification proposed in E01-S03 (no calls leave the machine; loopback allowed) plus **D-3** for "private network".
- **C-4 "JSON-only, no side channels" vs logging and storage.** E06-S03 says no side channels; SRS-A NFR-005 requires per-job logs (seed, model_id, output hash); SRS-B §4.3 has an "artifact manager" that persists outputs, and §3.3 keeps reproducibility metadata. Clarification proposed in E06-S03 (logs and stored metadata are allowed; they never change the result and are not a second input or output channel).
- **C-5 Determinism vs seed derivation.** SRS-A §9.1 derives the master seed from `job_id` when no seed is given, and the response echoes `job_id`. Two requests with different `job_id`s therefore cannot be byte-identical. "Identical input" must include `job_id` (or exclude it from the hash). Clarification proposed in E06-S02.
- **C-6 SRS-B REQ-004..022 are not engineering statements.** They paste the Greek answers verbatim and some negations are inverted in meaning: REQ-007 "shall not enforce remote LLM" (should be "shall not use a remote LLM"), REQ-014 "shall not enforce visual density" (the answer was "not dense; clear about content and duration"). Not a functionality change; recommend rewriting them in English as testable statements or marking SRS-A as the normative source (D-1).

### 2.3 Gaps (in a source document but not in the stories)

These are existing requirements, not new scope. Adding them to the stories makes the backlog match the SRS.

| ID | Requirement in SRS-A / SRS-B / Q | Suggested home |
|---|---|---|
| G-1 | User-supplied style tags (Q D3, SRS-A UC-02, SRS-B `style_context`) | E04-S03 criterion, or new story E04-S04 |
| G-2 | Error contract: empty script, invalid JSON, model failure, segmentation failure, duration reconcile, prompt failure, camera continuity, determinism config, style-tag policy (SRS-A §10) | New story E02-S04 "Errors and validation", or criteria spread over the owning stories |
| G-3 | No partial success: `succeeded` implies a full scene list (SRS-A §10, §12, UC-02) | E02-S03 criterion |
| G-4 | Text normalization: UTF-8 NFC, Unix newlines, trailing whitespace (SRS-A §9.3) | E02-S01 criterion (needed by E06-S02) |
| G-5 | Seed derivation per scene `f(job_id, scene_index, master_seed, scene_id)` and `seeds.strategy` (SRS-A UC-06, FR-006, §9.1) | E01-S01 or new story E06-S04 "Seed strategy" |
| G-6 | Duration model: proportional to token count, floor D_MIN, reconciliation, ε = 1e-6 (SRS-A §8.4, §9.6) | E05-S02 criteria |
| G-7 | Camera continuity rule and documented priority order when narrative and continuity conflict (SRS-A §8.5) | E04-S02 criteria |
| G-8 | Style tags sorted lexicographically; at least one tag per scene if policy requires (SRS-A FR-004, UC-04) | E04-S03 criteria |
| G-9 | Scene ordering: `scene_order` integer, unique, ascending (SRS-A §9.2) | E03-S01 criterion |
| G-10 | Logging per job: job_id, seed, model_id, template_version, segmentation decisions, output hash (SRS-A NFR-005, §9.5) | New story E06-S04 or E06-S05 "Job log and reproducibility metadata" |
| G-11 | Memory ≤ 16 GB placeholder (NFR-002) | E06-S01 criterion |
| G-12 | Reliability ≥ 99.9 % on N ≥ 1000 valid inputs (NFR-004) | E06-S01 or separate story |
| G-13 | Single configured `model_id`; prompt templates versioned (SRS-A §9.4, §9.5) | E01-S03 or E06-S02 criteria |
| G-14 | Security: sanitize input text and paths, reject path traversal (SRS-B §3.3) | New story or E02-S01 criterion |
| G-15 | Optional `desired_duration` input and `warnings[]` output (SRS-B only) | Depends on D-1 |

### 2.4 Items in the stories with no source (invented, but harmless)

| Story | Item | Comment |
|---|---|---|
| E01-S02 | "Non-English rejected" | Q says "English only"; rejecting is a reasonable reading but needs a detection rule and an error code that no SRS defines (D-7) |
| E04-S01 | "Prompt length bounds" | No number anywhere; propose one (see E04-S01) |
| E05-S03 | "Weights in (0,1] or documented scale" | SRS-A only says `number` |
| E06-S03 | "Contract tests only" | Reads as "only contract tests are allowed", which contradicts golden and hash tests in SRS-A §13; reword |
| E07 | priority and estimates for answers that were "-" | Fine as placeholders |
| Tracking | `tools/epics_stories_english.py`, "component SRS" | The file is generated; name the SRS file and version it links to |

## 3. Per-story review: criteria consistency and testability

Legend for **Testable?**: Yes / Weak (checkable but proves little) / No (no number, no definition, or negative).
Every "Proposed criteria" list **keeps the original criterion** and makes it measurable.

### Epic E01 — Purpose & environment

**US-SSA-E01-S01 Scene list + prompts** (96, 2–4 d)
- Issue: the story is the whole product in one line (scenes, prompts, styles, ControlNet/LoRA, seeds) and overlaps E04-S01..03 and E05-S01. "Validates against schema" names no schema.
- Testable? Weak.
- Proposed criteria:
  - C1 Output validates against the response schema `<name, version>` (SRS-A §7.2, or the one chosen in D-1).
  - C2 For the reference script `fixtures/ref-01`, `scenes` has ≥ 1 item and every scene has the required fields filled (`scene_id`, `scene_order`, `duration_seconds`, `refined_visual_prompt`, `style_tags`, `camera_cues`, `seeds`).
  - C3 ControlNet and LoRA hints are present per scene in the agreed shape (present, possibly empty, when the scene needs none).
- Improvement: retitle "End-to-end scene output (thin slice)" and state that E04 and E05 deepen the fields. No functionality removed.

**US-SSA-E01-S02 English only** (95)
- Issue: "rejected" has no rule (how is language detected, what about names, foreign quotes, short scripts), and no error code exists.
- Testable? No.
- Proposed criteria:
  - C1 `options.language` other than `en` is rejected with `SSA_INVALID_JSON` (schema enum, SRS-A §7.1).
  - C2 A script whose text is detected as non-English (detector and threshold named in the design, for example ≥ X % of sentences) is rejected with a dedicated error code, status `failed`, no scenes.
  - C3 An English script with foreign proper names or a short foreign quote is accepted (fixture).
- Needs your decision: D-7 (whether content detection is wanted, or only the language option).

**US-SSA-E01-S03 Local LLM only** (94)
- Issue: "Network calls absent" is a negative criterion; it conflicts with a localhost API or LLM server (C-3).
- Testable? No as written.
- Proposed criteria:
  - C1 During a full analysis, no connection is opened to any non-loopback address (checked by a test that blocks or records outbound sockets, SRS-A NFR-006 "network capture").
  - C2 The model is loaded from a configured local path or local runtime; no code path calls a remote API (code audit checklist in the PR).
  - C3 With the network disabled, the reference script analysis succeeds.
- Improvement: mention the single configured `model_id` (G-13).

### Epic E02 — Inputs

**US-SSA-E02-S01 JSON input contract** (91)
- Issue: "Schema tests" names no cases. Conflicting contracts (C-1).
- Testable? Weak.
- Proposed criteria:
  - C1 A valid request (fixture) is accepted.
  - C2 Missing required field, extra field (`additionalProperties: false`), wrong `request_type`, `job_id` outside 8–64 chars or charset, empty or whitespace-only text: each rejected with its error code (SRS-A §7.3, §10).
  - C3 Text is normalized (NFC, Unix newlines, trailing whitespace) before processing; two inputs that differ only in these produce the same output (G-4).

**US-SSA-E02-S02 Long scripts supported** (90)
- Issue: "multi-minute" and "Stress test passes" have no size and no pass condition.
- Testable? No.
- Proposed criteria:
  - C1 A script of 7,500 words (≈ 5 minutes of speech, SRS-A NFR-001) completes with status `succeeded` and every sentence assigned (link to E03-S01).
  - C2 A script of 2× that size either succeeds or fails with a clear error code, never a crash or a partial result (supports "no maximum length" without promising infinite size; see D-4).
- Improvement: state that the longest supported size is a measured number recorded in the release notes.

**US-SSA-E02-S03 Single full pass** (89)
- Issue: "One request" is ambiguous: one API call from the client (Q B3), or one LLM call? SRS-A UC-01 allows internal chunking if deterministic.
- Testable? Weak.
- Proposed criteria:
  - C1 The client sends the whole script in one request and receives the full scene list in its response; no client-side splitting or merging is needed.
  - C2 If the implementation chunks internally, chunk boundaries and merge order are deterministic (same input, same seed, same output).
  - C3 `succeeded` is returned only with the complete scene list; otherwise `failed` (G-3).

### Epic E03 — Segmentation

**US-SSA-E03-S01 Variable scene count** (98)
- Issue: "Every sentence assigned" needs a sentence-splitting rule, and the output schema carries no link from scene to text, so the criterion cannot be checked from the output alone.
- Testable? No from the output; Yes if a source span is added.
- Proposed criteria:
  - C1 Every sentence of the normalized input (sentence splitter named in the design) belongs to exactly one scene; scenes are contiguous and in text order.
  - C2 No hard cap on scene count: a fixture with many scenery changes yields one scene per change.
  - C3 `scene_order` values are unique integers, ascending from 0 (G-9).
- Needs your decision: D-8 (add a source-span field to each scene so C1 can be checked from the output).

**US-SSA-E03-S02 Scenery-based boundaries** (97)
- Issue: "Golden script tests" does not say what the golden answer is. SRS-A §13 uses an output hash, which proves determinism, not correct boundaries.
- Testable? No as written.
- Proposed criteria:
  - C1 A set of ≥ 5 annotated scripts (human-marked boundaries) is stored in the repo; each covers one trigger: location change, character enter/exit, action-context change, and one with no change.
  - C2 On each annotated script, detected boundaries match the annotation (exact, or within ± 1 sentence; tolerance to agree).
  - C3 A paragraph with no scenery change does not produce a split.
- Improvement: keep the hash golden test too, but under E06-S02.

**US-SSA-E03-S03 No manual overrides in v1** (96)
- Issue: "No manual edit hooks" is a negative, checkable only by inspection. Must not be read as forbidding user-supplied style tags (Q D3).
- Testable? Weak (inspection).
- Proposed criteria:
  - C1 The request schema has no field that sets or edits scene boundaries; a request with such a field is rejected (`additionalProperties: false`).
  - C2 The only user inputs that influence output are the documented ones (text, seed, language, and style tags if G-1 is accepted).
- Improvement: note in the story that user style tags are not a "manual override".

### Epic E04 — Prompt refinement

**US-SSA-E04-S01 Clarity over density** (84)
- Issue: "Prompt length bounds" has no numbers; "tied to duration" has no rule.
- Testable? No.
- Proposed criteria:
  - C1 Each `refined_visual_prompt` is non-empty and between MIN and MAX words/tokens (proposal: 10–60 words or ≤ 77 CLIP tokens, to match the image engine; numbers to confirm).
  - C2 No prompt repeats the same descriptor more than once (simple duplicate-term check; "not visually dense noise").
  - C3 Each prompt states the subject, the setting and the action of its scene (checked on the annotated fixtures).
- Needs your decision: D-9 (what "tied to duration" means).

**US-SSA-E04-S02 Camera direction** (83)
- Issue: "non-empty strings" does not check continuity, which is the point of the story (Q D2, SRS-A §8.5).
- Testable? Weak.
- Proposed criteria:
  - C1 `camera_cues` per scene names a shot type and an angle from a fixed vocabulary (list in the design; SRS-B "prefer explicit enumerations").
  - C2 Consecutive scenes without a narrative cut do not contradict each other (rule table in the design, for example no 180° flip without a cut).
  - C3 The priority order when narrative and continuity conflict is documented and tested on one fixture.
  - C4 Unsatisfiable continuity fails with `SSA_CAMERA_CONTINUITY_FAILED`.

**US-SSA-E04-S03 Style tags per scene** (82)
- Issue: "Tags array present" passes with an empty array; user-supplied tags missing (G-1).
- Testable? Weak.
- Proposed criteria:
  - C1 Every scene has `style_tags` with ≥ 1 tag, sorted by Unicode code point (FR-004).
  - C2 Tags come from a documented vocabulary or format the image engine accepts.
  - C3 When the request contains user style tags, they appear in the output per the documented rule (G-1, D-10).

### Epic E05 — Output schema

**US-SSA-E05-S01 Schema fields** (89)
- Issue: overlaps E01-S01; field shapes for ControlNet, LoRA and keyframes are undefined (`object`, `array` of anything); the criterion depends on another product (Image engine) that may not exist yet.
- Testable? Weak / external.
- Proposed criteria:
  - C1 The response schema defines the shape of every field: location, characters, actions, camera, style, seeds, ControlNet, LoRA, keyframes (item types, required/optional).
  - C2 A contract test validates sample output against the Image engine's published input schema (or a stub of it).
  - C3 When the Image engine is available: one scene flows through a minimal pipeline path (keeps the original criterion).

**US-SSA-E05-S02 Durations** (88)
- Issue: "Sum consistency checks" has no tolerance; the duration rule is only in SRS-A.
- Testable? Weak.
- Proposed criteria:
  - C1 Every `duration_seconds` > 0 and ≥ D_MIN.
  - C2 Sum of scene durations equals `proposed_total_duration_seconds` within ε = 1e-6 (or exact in integer ms).
  - C3 Durations are proportional to scene text length per SRS-A §8.4 (test on a fixture with known token counts).
  - C4 Irreconcilable total fails with `SSA_DURATION_RECONCILE_FAILED`.

**US-SSA-E05-S03 Priority weights** (87)
- Issue: the meaning of the weight and who uses it are not defined; "(0,1] or documented scale" leaves the scale open. Name collision with the planning field `priority_weight`.
- Testable? Weak.
- Proposed criteria:
  - C1 Every scene has `priority_weight` in the chosen scale (default (0, 1]).
  - C2 The weight rule (what makes a scene more important) is documented and tested on one fixture where the expected order is obvious.
- Improvement: rename the planning field in the backlog to `backlog_priority` (documentation only; no product change).
- Needs your decision: D-5.

### Epic E06 — Non-functional

**US-SSA-E06-S01 Efficiency** (77)
- Issue: "Benchmark on reference HW": no hardware, no threshold, no pass rule.
- Testable? No.
- Proposed criteria:
  - C1 Reference hardware is written down (CPU, GPU and VRAM, RAM, OS, model and quantization).
  - C2 The 7,500-word script completes in ≤ T_PROC (placeholder 300 s) on that hardware.
  - C3 Peak memory ≤ T_MEM (placeholder 16 GB) (G-11).
  - C4 The benchmark result is recorded per release.
- Needs your decision: D-11 (reference hardware and real thresholds).

**US-SSA-E06-S02 Determinism** (76)
- Issue: "bit-identical" with a local LLM holds only under fixed conditions; "Hash tests" does not say what is hashed. See C-5 about `job_id`.
- Testable? Yes once the conditions are fixed.
- Proposed criteria:
  - C1 Same normalized request (including `job_id` and seed), same `model_id` and model file hash, same `template_version`, same runtime version, same machine -> SHA-256 of the canonical JSON output is identical over 10 consecutive runs.
  - C2 Canonical JSON is defined: fixed key order, fixed number formatting (SRS-A §9.6).
  - C3 Golden hash test on the reference script is part of the test suite (SRS-A §13).
  - C4 Missing or invalid seed policy fails with `SSA_DETERMINISM_CONFIG_INVALID`.
- Needs your decision: D-12 (does "100 %" also mean across different machines/GPUs?).

**US-SSA-E06-S03 JSON-only I/O** (75)
- Issue: "no side channels" vs required logging and stored metadata (C-4); "Contract tests only" can be misread as "no other tests".
- Testable? Weak.
- Proposed criteria:
  - C1 The component's only functional input is the request JSON and its only functional output is the response JSON (plus documented config such as model path).
  - C2 Logs and stored reproducibility metadata never change the result and are not read back as input.
  - C3 Contract tests cover the request and response schemas (reworded from "Contract tests only").

### Epic E07 — Future extensions

**US-SSA-E07-S01 / S02** (43 / 42)
- Kept as deferred placeholders. Improvement: state explicitly "Not in v1; no code, no stub" and mark status `deferred` so a tool sorting by priority does not pull them into a sprint.

## 4. Structural improvements (no functionality removed)

1. **Link every story to its SRS requirement** (FR-SSA-00x, NFR-SSA-00x, §) in a new line under the planning fields. The Tracking section already asks for this.
2. **Add a `depends_on` field.** Suggested order, which differs from the priority numbers: E02-S01 input contract and E05-S01 schema shapes first (every other story produces or reads them), then E01-S01 thin slice, E03-S01, E03-S02, E05-S02, E04-S01..03, E05-S03, E06-S02 harness (best started early, since every story must keep determinism), E06-S01. Today E03-S01 (98) ranks above the contract it needs (91, 89).
3. **Mark constraint stories** (E01-S02, E01-S03, E02-S03, E03-S03, E06-S02, E06-S03) with a tag such as `type: constraint` and add one line: "Once done, this check stays in the test suite and every later story must keep it green." Nothing is removed; it only makes them verifiable forever.
4. **Resolve overlap** between E01-S01 and E05-S01 by wording, not by deletion: E01-S01 = thin end-to-end slice; E05-S01 = complete field shapes.
5. **Split where a story is really two:** E04-S02 into "camera cue vocabulary" and "continuity rules"; E06-S01 into "latency" and "memory" if both thresholds stay. Optional.
6. **New stories for SRS requirements not yet in the backlog** (from 2.3): E02-S04 Errors and validation (G-2, G-14), E04-S04 User-supplied style tags (G-1, if D-10 says yes), E06-S04 Seed strategy (G-5), E06-S05 Job log and reproducibility metadata (G-10, G-13), E06-S06 Reliability soak test (G-12). These add coverage of existing requirements, not new scope.
7. **Shared fixtures:** one reference script (≈ 7,500 words) and a set of annotated short scripts, referenced by E02-S02, E03-S01/S02, E04, E05-S02, E06-S01/S02.
8. **Glossary at the top:** scene, scenery change, sentence, deterministic, reference hardware, canonical JSON (copy from SRS-A §1.5).
9. **Rename the planning field** `priority_weight` to `backlog_priority` to avoid confusion with the output field.
10. **Give ties a rule:** E01-S01 and E03-S03 both have 96.

## 5. Needs your decision (could change functionality)

Each item has a recommended default so you can just answer "ok".

| ID | Question | Recommended default |
|---|---|---|
| D-1 | SRS-A and SRS-B define different contracts (fields, endpoint, statuses, error codes). Which one is normative? | SRS-A (it has the normative JSON Schema and error table); SRS-B's extra inputs (`desired_duration`, `style_context`) and `warnings[]` are decided in D-10/D-13 |
| D-2 | Synchronous call (result in the response) or async jobs (queued/running, cancel)? | Synchronous in v1; keep the status enum for later |
| D-3 | Interface: CLI, HTTP on localhost, or both? Is "private network" allowed, given "no network calls"? | CLI reading a JSON file plus optional localhost HTTP; no private network in v1 |
| D-4 | "No maximum length": a measured supported size with a clear error beyond it, or truly unlimited (internal chunking required)? | Supported size measured and documented; deterministic internal chunking above the model's context |
| D-5 | What does the per-scene `priority_weight` mean, who uses it, and what scale? | Importance of the scene for the story (0, 1], used by downstream engines to allocate quality/time |
| D-6 | Q C1 says "give only scene duration": only durations, not start/end timestamps? | Yes: durations only; timestamps can be derived downstream |
| D-7 | English only: reject by the `language` option only, or also detect non-English text? | Both; foreign names and short quotes allowed |
| D-8 | Add a source-span field (sentence or character range) to each scene so coverage is checkable? | Yes, optional field `source_span` |
| D-9 | "Prompts tied to duration": how? (longer scene, more detail? or the prompt states the duration?) | Prompt length bounds scale with duration bands; duration itself stays in `duration_seconds` |
| D-10 | User-supplied style tags: replace generated tags, merge with them, or only allowed values? | Merge: user tags first, generated tags added, sorted |
| D-11 | Reference hardware and real thresholds for latency and memory? | Your development PC; T_PROC 300 s, T_MEM 16 GB until measured |
| D-12 | "100 % deterministic": on the same machine and setup only, or across machines and GPUs? | Same machine, same model file, same runtime and settings (cross-hardware is not reliably achievable with LLM inference) |
| D-13 | Keep SRS-B extras: `global_plan` (style_policy, pacing_policy) and `warnings[]`? | Keep `warnings[]`; defer `global_plan` policies |
| D-14 | Seed when the request gives none: derive from `job_id` with an application secret (SRS-A §9.1), or require an explicit seed? | Derive from `job_id`; the secret is configuration, never logged |

## 6. Suggested next step

Answer D-1 and D-12 first: they decide the contract and what "deterministic" can promise, and most criteria above depend on them. The rest can take the defaults and be applied to the story file in one pass.
