# Semantic Scene Analyzer (SSA)

## What it is
An offline Python command-line tool that turns a full English script, wrapped in JSON, into an ordered and validated list of scenes with prompts, camera cues, style tags, durations, weights and seeds. It is the first engine in the visual pipeline (before PRE, IMG and VGEN).

## What it does now
- Inputs: `ssa analyze <request.json>` validates the request against the contract and normalizes the script text; invalid requests get a failed response with an error code ([`docs/error-codes.md`](docs/error-codes.md)) ([US-SSA-E02-S01](stories/EPICS_AND_STORIES.md)).
- Output contract: `src/ssa/schemas/response.schema.json` defines every scene field and is checked against img-engine's request ([US-SSA-E05-S01](stories/EPICS_AND_STORIES.md)).
- Local model: `ssa.llm.LocalModel` calls the local Ollama on loopback only ([US-SSA-E01-S03](stories/EPICS_AND_STORIES.md)).
- Analysis (first version): a valid request goes to the local model once and comes back as a schema-valid list of scenes with location, characters, actions, prompt, duration, seed and keyframes. ControlNet and LoRA hints are null; camera cues, style tags and weights come from the stories below ([US-SSA-E01-S01](stories/EPICS_AND_STORIES.md)).
- Determinism: the same request gives byte-identical JSON on the same machine, model and settings. Without a request seed the seed comes from `SSA_SEED_SECRET` ([US-SSA-E06-S02](stories/EPICS_AND_STORIES.md)).
- English only: non-English script text is refused with `NON_ENGLISH_TEXT` by an offline rule ([US-SSA-E01-S02](stories/EPICS_AND_STORIES.md)).
- Segmentation: the script is split into sentences by a fixed rule, and every sentence belongs to exactly one scene; each scene reports its `source_span` ([US-SSA-E03-S01](stories/EPICS_AND_STORIES.md)). A new scene starts only on a change of place, people or kind of action, and always at a slugline ([US-SSA-E03-S02](stories/EPICS_AND_STORIES.md)).
- Long scripts: the text is cut into fixed chunks of at most 1,500 words, one model call each, merged back in order; a 7,500-word fixture is tested ([US-SSA-E02-S02](stories/EPICS_AND_STORIES.md)).
- Durations: each scene's time is proportional to its words (2.5 words per second, at least 2 s), and the durations add up exactly to the proposed total ([US-SSA-E05-S02](stories/EPICS_AND_STORIES.md)).
- Prompts: every prompt is cleaned by fixed rules: no repeats, it names who, what and where, and its length grows with the scene's duration (up to 25, 40 or 60 words) ([US-SSA-E04-S01](stories/EPICS_AND_STORIES.md)).
- Camera: each scene gets a shot size, an angle and a camera movement from a fixed list; at the same place the shot changes one step at a time ([US-SSA-E04-S02](stories/EPICS_AND_STORIES.md)).
- Style: each scene gets sorted style tags (always `cinematic`, plus time of day, inside/outside and weather when the text says so); tags in `input.options.style_tags` are added to every scene ([US-SSA-E04-S03](stories/EPICS_AND_STORIES.md)).
- Weights: each scene's weight is its importance in (0,1] (longer scenes with more people and actions weigh more; the top scene is 1.0) ([US-SSA-E05-S03](stories/EPICS_AND_STORIES.md)).
- JSON only: stdout holds only the response JSON line; logs go to stderr, and wrong arguments also get a JSON answer ([US-SSA-E06-S03](stories/EPICS_AND_STORIES.md)).
- Efficiency: `python tools/benchmark.py` times the 7,500-word script and checks it against 300 s and 16 GB; results are in [`docs/benchmarks.md`](docs/benchmarks.md) ([US-SSA-E06-S01](stories/EPICS_AND_STORIES.md)).

Next steps: see the build order in [`docs/phase-0/dependency-graph.md`](docs/phase-0/dependency-graph.md).

## What it will do
- Inputs: one JSON request with the whole script (SRS-A §7.1).
- Segmentation: a new scene on location, character or action change; every sentence covered.
- Scenes: clear prompts, camera continuity, style tags, ControlNet/LoRA hints, keyframes.
- Output: per-scene and total duration, priority weights, seeds; byte-identical for identical input.
Details and status: [`docs/phase-0/overview.md`](docs/phase-0/overview.md).

## Architecture in brief
`cli.py` -> `request.py` (validate, normalize) -> `pipeline.py` -> `segment.py` + `llm.py` -> `enrich.py` -> `durations.py` / `weights.py` / `determinism.py` -> `response.py`. See [`docs/phase-0/architecture.md`](docs/phase-0/architecture.md) and [`docs/phase-0/data-model.md`](docs/phase-0/data-model.md).

## Getting started
Requirements: Python 3.11 (Windows or Linux), no network at runtime, [Ollama](https://ollama.com) running locally with an installed model (see [`docs/phase-0/environment.md`](docs/phase-0/environment.md)).

Configuration: `SSA_MODEL_ID` (e.g. `mistral:latest`, required), `SSA_OLLAMA_URL` (default `http://127.0.0.1:11434`, loopback only), `SSA_LLM_TIMEOUT_S` (default 300), `SSA_SAMPLES` (odd, 1-9, default 1: answers per chunk for the scene-start vote; more is slower), `SSA_SEED_SECRET` (at least 16 characters; needed only for requests without `determinism.seed`; keep it private).

Windows (PowerShell):
```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
$env:SSA_MODEL_ID = "mistral:latest"; pytest -m ollama   # optional, uses the local Ollama
ruff check .
ssa analyze tests\fixtures\requests\ref-01.json   # needs SSA_MODEL_ID
```
Linux:
```bash
python3.11 -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
pytest
SSA_MODEL_ID=mistral:latest pytest -m ollama   # optional, uses the local Ollama
ruff check .
SSA_MODEL_ID=mistral:latest ssa analyze tests/fixtures/requests/ref-01.json
```
Database migrations: none (no database).

## Project layout
```
src/ssa/            package (one module per responsibility)
src/ssa/schemas/    request and response JSON Schemas
tests/              pytest suite mirroring src/ssa, fixtures in tests/fixtures/
tools/              benchmark script
stories/            epics and stories (source of the work)
docs/phase-0/       plan: overview, architecture, data model, questions ...
docs/run-log/       run logs per phase and story
docs/sources/       requirement sources (SRS, review)
docs/error-codes.md error codes with causes and client actions
```

## For agents and contributors
- Plan: `docs/phase-0/`; stories: `stories/EPICS_AND_STORIES.md` (status per story).
- Conventions: `docs/phase-0/architecture.md` (Conventions table). Comments: guide blocks (`STORY-GUIDE`) become summary headers when a story implements a file.
- Rules: tests alongside code, one story per branch and pull request, never push to `main`.
- Open questions: `docs/phase-0/assumptions-and-questions.md`.
