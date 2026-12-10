# Overview

**Summary**
- Semantic Scene Analyzer (SSA): an offline Python CLI that turns a JSON-wrapped English script into an ordered, validated list of scenes with prompts, camera cues, style tags, durations, weights and seeds.
- Plan from 18 v1 stories in 6 epics (plus 2 deferred); SRS-A is assumed to be the normative contract (Q-1).
- Round 2: Q-1 (error codes) and Q-4 answered; 16 open questions.

## What it is and who uses it
First engine in the visual chain (before PRE, IMG, VGEN). Used by pipeline engineers through a JSON file; results consumed by downstream engines.

## Main flow
```mermaid
flowchart LR
  F[request.json] --> V[validate + normalize] --> S[segment with local LLM] --> E[enrich scenes] --> T[durations, weights, seeds] --> O[validated canonical JSON]
```

## Key decisions
| Decision | Choice | Ref |
|---|---|---|
| Normative contract | request: SRS-A §7.1/§7.3; error codes: newer SRS §9 + one per case; response names open | A-1, Q-1, Q-18 |
| Interface | synchronous CLI, file in, stdout out | A-2, Q-3 |
| LLM | in-process llama.cpp, local GGUF model | A-5, Q-5 |
| Storage | none | data-model.md |
| First story | US-SSA-E02-S01 JSON input contract | dependency-graph.md |

## Stack
Python 3.11, jsonschema 4.26.0, pytest, ruff; llama-cpp-python later (Q-5).

## State of this round
- Round 2, 16 open questions in `assumptions-and-questions.md` (Q-1 and Q-4 answered, Q-18 added).
- The skeleton imports and its test suite runs: stubs raise `NotImplementedError`, story tests are marked skipped until their story is built.

## Size note
18 v1 stories in 6 epics: medium. Read first: this overview, `dependency-graph.md` (order), `assumptions-and-questions.md` (Q-1 first), `architecture.md` (conventions). `data-model.md` is short because there is no database.
