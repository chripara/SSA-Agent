# Software Requirements Specification — Semantic Scene Analyzer

**Component:** Semantic Scene Analyzer (`SSA`)
**Alignment:** ISO/IEC/IEEE 29148 practice, adapted.
**Status:** Draft for review (clean, refined).
**Runtime baseline:** Python 3.11, local LLM only, fully offline, JSON in / JSON out.
**Backlog:** [`EPICS_AND_STORIES.md`](EPICS_AND_STORIES.md)

---

## 1. Introduction

### 1.1 Purpose
Define what the Semantic Scene Analyzer SHALL do: turn a full English script (JSON-wrapped) into an ordered, validated list of scenes with per-scene metadata for downstream PRE/IMG/VGEN.

### 1.2 Scope
Scenery-based automatic segmentation; per-scene structured fields (location, characters, actions, camera cues, style cues, seeds, ControlNet/LoRA hints, keyframes, duration, weight); local LLM only; deterministic JSON output. Out of scope: prompt-to-image refinement detail (PRE owns final prompts), multi-language, manual segmentation overrides (v1).

### 1.3 Definitions
**Scene** — a contiguous narrative unit ending on a scenery change (location, character set, or action context). **Segmentation** — splitting the script into scenes. **Scene object** — the per-scene JSON record.

---

## 2. Overall description

### 2.1 Product perspective
First engine in the visual chain. Replaceable, JSON-contract-based. Local LLM (no remote). Deterministic outputs are a hard requirement (100% deterministic per the questionnaire).

### 2.2 Operational environment
Python 3.11, local quantized instruct LLM, offline. JSON in, JSON out — no side channels.

---

## 3. Stakeholder needs (informative)
From the questionnaire: split text into scenes and emit prompts/styles/ControlNet/seed/LoRA options; English only; local LLM only (no remote); JSON input of the whole script (no max length, multi-minute scripts); produce as many scenes as needed with per-scene duration; scenery-based segmentation; automatic (no manual overrides); clear (not "visually dense") prompts tied to duration; camera direction with continuity; style tags per scene; output schema = location, characters, actions, camera cues, style cues, seeds, ControlNet/LoRA, keyframes; per-scene + total duration; per-scene priority/weight; efficient; 100% deterministic; JSON-only modular I/O.

---

## 4. Use cases
- **UC-01 Segment:** full script JSON → ordered scenes JSON.
- **UC-02 Reproduce:** same script + pinned model → identical scenes JSON.
- **UC-03 Reject:** non-English or malformed input → structured error.

---

## 5. Functional requirements (testable)

| ID | Requirement | Acceptance (summary) | Phase |
|----|-------------|----------------------|-------|
| **FR-SSA-001** | Accept a full English script **JSON-wrapped** (no max length) and output an ordered scene list. | Schema-valid output; long-script stress test passes. | mvp |
| **FR-SSA-002** | Segment **scenery-based**: a new scene on location/character/action change. | Golden-script segmentation tests pass. | mvp |
| **FR-SSA-003** | Produce a **variable scene count** covering the whole text. | Every sentence assigned to a scene. | mvp |
| **FR-SSA-004** | Be **fully automatic** (no manual overrides in v1). | No manual edit hooks. | mvp |
| **FR-SSA-005** | Use a **local LLM only**; no remote APIs. | Network-off test passes. | mvp |
| **FR-SSA-006** | English only. | Non-English rejected. | mvp |
| **FR-SSA-007** | Emit per-scene **schema fields**: location, characters, actions, camera cues, style cues, seeds, ControlNet/LoRA hints, keyframes. | Integration test with IMG on a minimal path. | mvp |
| **FR-SSA-008** | Emit **per-scene duration** and a **proposed total** video duration. | Per-scene durations sum to total. | mvp |
| **FR-SSA-009** | Emit a **per-scene priority/weight**. | Weights in (0,1] or documented scale. | mvp |
| **FR-SSA-010** | Provide **clear prompts** (clarity over density) with **camera continuity** hints and **style tags** per scene. | Prompt length bounds; camera cues non-empty; tags present. | rich |
| **FR-SSA-011** | Be **deterministic**: identical input + pinned model → identical JSON. | Hash test passes. | mvp |
| **FR-SSA-012** | **JSON-only** modular I/O (no side channels). | Contract tests only. | mvp |

---

## 6. Non-functional requirements (measurable)

| ID | Attribute | Statement | Verification |
|----|-----------|-----------|--------------|
| **NFR-001** | Determinism | 100% — identical input + pinned model → identical JSON. | Hash diff |
| **NFR-002** | Efficiency | Reasonable runtime on multi-minute scripts (baselined before RC). | Benchmark |
| **NFR-003** | Offline | Local LLM only; zero network. | Network-blocked test |
| **NFR-004** | Modularity | JSON in / JSON out; replaceable. | Contract tests |
| **NFR-005** | Validation | LLM output passes strict schema validation before handoff. | Schema gate |

---

## 7. Output contract (scene JSON)

```json
{
  "schema_version": "1.0.0",
  "total_duration_s": 0,
  "scenes": [
    {
      "index": 0,
      "duration_s": 0,
      "weight": 1.0,
      "location": "<string>",
      "characters": ["<string>"],
      "actions": ["<string>"],
      "camera_cues": ["<string>"],
      "style_cues": ["<string>"],
      "seed": null,
      "controlnet": ["<string>"],
      "lora": ["<string>"],
      "keyframes": ["<string>"],
      "prompt": "<clear scene prompt>"
    }
  ]
}
```

Consumed by PRE (refinement) and, via the orchestrator, by IMG/VGEN.

---

## 8. Determinism
100% deterministic is required. Use a pinned local model revision, seeded/greedy decoding, fixed normalization and stable ordering, and canonical JSON for tests. The LLM output SHALL pass strict schema validation before it is emitted (post-validation guards contract drift).

---

## 9. Error handling
Codes: `INVALID_INPUT`, `SCHEMA_VALIDATION_FAILED`, `UNSUPPORTED_LANGUAGE`, `MODEL_NOT_FOUND`, `INTERNAL_ERROR`. SSA SHALL NOT emit `succeeded` with incomplete scenes (no partial coverage) unless an explicit, documented partial mode is enabled.

---

## 10. Acceptance criteria (selected)

| FR | Test | Expected |
|----|------|----------|
| FR-SSA-002 | Golden script | Scene cuts on scenery change |
| FR-SSA-003 | Coverage check | Every sentence in a scene |
| FR-SSA-008 | Duration sum | Per-scene sums to total |
| FR-SSA-011 | Same input twice | Identical JSON (hash) |
| FR-SSA-006 | Non-English input | Rejected |

---

## 11. Traceability & change policy
Each FR maps to a story in [`EPICS_AND_STORIES.md`](EPICS_AND_STORIES.md). **Change policy:** SOLID / Open–Closed — extend with new stories; modify existing only when necessary.
