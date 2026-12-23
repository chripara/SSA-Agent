# Epics & User Stories — Semantic Scene Analyzer

This document is **English-only**. Each **Epic** groups related capabilities; each **User Story**
states intent in standard form with concrete acceptance criteria. Stories are sized for planning
(sprints) and can be imported into Jira, Azure DevOps, or similar tools.

## Planning fields (on every story)

- **priority_weight** — integer; **higher** = typically **earlier** in the backlog toward the MVP / vertical slice (integration spine, safety, and core engines rank above nice-to-haves). Sort descending in your tracker when sequencing.
- **estimate** — indicative **wall-clock effort** for **one engineer** (ranges like `2–4 d` are normal; not story points). Refine per ticket after refinement.

---
## Epic E01 — Purpose & environment

Break full English scripts into scenes with structured JSON; local LLM only; deterministic outputs.
### US-SSA-E01-S01: Scene list + prompts

- **priority_weight:** 96 · **estimate:** 2–4 d

- **status:** in-review

- **As a** pipeline engineer,
- **I want** structured scenes with prompts, styles, ControlNet/LoRA hints, seeds.
- **So that** downstream engines receive actionable data.

**Acceptance criteria**

- [ ] JSON validates against schema.

---
### US-SSA-E01-S02: English only

- **priority_weight:** 95 · **estimate:** 2–4 d

- **status:** in-review

- **As a** pipeline engineer,
- **I want** monolingual pipeline in v1.
- **So that** predictable NLP.

**Acceptance criteria**

- [ ] Non-English rejected.

---
### US-SSA-E01-S03: Local LLM only

- **priority_weight:** 94 · **estimate:** 2–4 d

- **status:** todo

- **As a** pipeline engineer,
- **I want** no remote APIs.
- **So that** privacy/offline.

**Acceptance criteria**

- [ ] Network calls absent.

---
## Epic E02 — Inputs

JSON-wrapped full text; long scripts; no batch of separate files.
### US-SSA-E02-S01: JSON input contract

- **priority_weight:** 91 · **estimate:** 1–3 d

- **status:** in-review

- **As a** integrator,
- **I want** script embedded in JSON.
- **So that** typed integration.

**Acceptance criteria**

- [ ] Schema tests.

---
### US-SSA-E02-S02: Long scripts supported

- **priority_weight:** 90 · **estimate:** 1–3 d

- **status:** in-review

- **As a** integrator,
- **I want** multi-minute video scripts in one shot.
- **So that** real workloads.

**Acceptance criteria**

- [ ] Stress test passes.

---
### US-SSA-E02-S03: Single full pass

- **priority_weight:** 89 · **estimate:** 1–3 d

- **status:** in-review

- **As a** integrator,
- **I want** no external batching of fragments required.
- **So that** simple orchestration.

**Acceptance criteria**

- [ ] One request yields full segmentation.

---
## Epic E03 — Segmentation

Scenery-based cuts; automatic; duration per scene.
### US-SSA-E03-S01: Variable scene count

- **priority_weight:** 98 · **estimate:** 3–7 d

- **status:** in-review

- **As a** showrunner,
- **I want** as many scenes as needed to cover text.
- **So that** complete coverage.

**Acceptance criteria**

- [ ] Every sentence assigned to a scene.

---
### US-SSA-E03-S02: Scenery-based boundaries

- **priority_weight:** 97 · **estimate:** 3–7 d

- **status:** in-review

- **As a** showrunner,
- **I want** new segment on location/character/action context change.
- **So that** meaningful cuts.

**Acceptance criteria**

- [ ] Golden script tests.

---
### US-SSA-E03-S03: No manual overrides in v1

- **priority_weight:** 96 · **estimate:** 3–7 d

- **status:** in-review

- **As a** showrunner,
- **I want** fully automatic segmentation.
- **So that** repeatable runs.

**Acceptance criteria**

- [ ] No manual edit hooks.

---
## Epic E04 — Prompt refinement inside SSA

Clear prompts, camera continuity hints, style tags—not ‘visually dense’ noise.
### US-SSA-E04-S01: Clarity over density

- **priority_weight:** 84 · **estimate:** 2–4 d

- **status:** in-review

- **As a** director,
- **I want** prompts readable and tied to duration.
- **So that** implementers understand intent.

**Acceptance criteria**

- [ ] Prompt length bounds.

---
### US-SSA-E04-S02: Camera direction

- **priority_weight:** 83 · **estimate:** 2–4 d

- **status:** in-review

- **As a** director,
- **I want** explicit camera + motion continuity.
- **So that** consistent visuals.

**Acceptance criteria**

- [ ] Camera cues non-empty strings.

---
### US-SSA-E04-S03: Style tags per scene

- **priority_weight:** 82 · **estimate:** 2–4 d

- **status:** in-review

- **As a** director,
- **I want** tags for stylization.
- **So that** image engine can consume.

**Acceptance criteria**

- [ ] Tags array present.

---
## Epic E05 — Output schema

Rich scene objects + totals + weights.
### US-SSA-E05-S01: Schema fields

- **priority_weight:** 89 · **estimate:** 2–4 d

- **status:** in-review

- **As a** data engineer,
- **I want** location, characters, actions, camera, style, seeds, CN/LoRA, keyframes.
- **So that** downstream parity.

**Acceptance criteria**

- [ ] Integration test with Image engine on a minimal pipeline path.

---
### US-SSA-E05-S02: Durations

- **priority_weight:** 88 · **estimate:** 2–4 d

- **status:** in-review

- **As a** data engineer,
- **I want** per-scene and total proposed duration.
- **So that** timeline planning.

**Acceptance criteria**

- [ ] Sum consistency checks.

---
### US-SSA-E05-S03: Priority weights

- **priority_weight:** 87 · **estimate:** 2–4 d

- **status:** in-review

- **As a** data engineer,
- **I want** per-scene weighting for downstream decisions.
- **So that** flexible composition.

**Acceptance criteria**

- [ ] Weights in (0,1] or documented scale.

---
## Epic E06 — Non-functional

Efficiency, full determinism, JSON modularity.
### US-SSA-E06-S01: Efficiency

- **priority_weight:** 77 · **estimate:** 1–3 d

- **status:** in-review

- **As a** QA lead,
- **I want** reasonable runtime on long scripts.
- **So that** usable iteration.

**Acceptance criteria**

- [ ] Benchmark on reference HW.

---
### US-SSA-E06-S02: Determinism

- **priority_weight:** 76 · **estimate:** 1–3 d

- **status:** in-review

- **As a** QA lead,
- **I want** bit-identical JSON for identical inputs.
- **So that** QA reliability.

**Acceptance criteria**

- [ ] Hash tests.

---
### US-SSA-E06-S03: JSON-only I/O

- **priority_weight:** 75 · **estimate:** 1–3 d

- **status:** in-review

- **As a** QA lead,
- **I want** no side channels.
- **So that** testability.

**Acceptance criteria**

- [ ] Contract tests only.

---
## Epic E07 — Future extensions

Optional roadmap—out of v1 scope.
### US-SSA-E07-S01: Thumbnail prompt generation

- **priority_weight:** 43 · **estimate:** 0.5–1 d

- **status:** deferred

- **As a** PM,
- **I want** auto prompts for thumbnails later.
- **So that** YouTube packaging improves.

**Acceptance criteria**

- [ ] Deferred; ticket placeholder only.

---
### US-SSA-E07-S02: Script rewriting assistant

- **priority_weight:** 42 · **estimate:** 0.5–1 d

- **status:** deferred

- **As a** writer,
- **I want** optional rewrite passes in future.
- **So that** drafting help.

**Acceptance criteria**

- [ ] Deferred.

---
## Tracking

- Link every story to tests and to the component SRS.
- Keep story IDs stable when renaming titles in your tracker.
- Override **priority_weight** / **estimate** for a specific story in `STORY_PLANNING_OVERRIDES` in `tools/epics_stories_english.py` (key = full story id).
