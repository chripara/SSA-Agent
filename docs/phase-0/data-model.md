# Data model

**Summary**
- No database: the system is a stateless JSON-in, JSON-out CLI. There are no tables and no migrations.
- The data model is the request and response JSON (SRS-A §7.1, §7.2) and two internal dataclasses.
- Inferred parts are marked *inf*.

## Entities
```mermaid
erDiagram
  REQUEST ||--|| SCRIPT_DOCUMENT : input
  REQUEST ||--o| OPTIONS : input
  RESPONSE ||--o| OUTPUT : has
  OUTPUT ||--|{ SCENE : scenes
  SCENE ||--|| SEEDS : seeds
  RESPONSE ||--o| ERROR : error
```

| Entity | Key fields (type) | Rules | Source |
|---|---|---|---|
| Request | `schema_version` (str `^1\.0\.\d+$`), `job_id` (str 8-64, `[A-Za-z0-9_-]`), `request_type` (`analyze_script`), `input` | `additionalProperties: false` | §7.1, §7.3 |
| ScriptDocument | `text` (str) | non-empty after Unicode trim, else `EMPTY_SCRIPT` | §7.3, Q-1 |
| Options | `language` (`en`), `determinism.seed` (int), `style_tags[]` (<= 20 unique, `^[a-z0-9][a-z0-9 -]{0,39}$`) | optional | §7.1; `style_tags` added by US-SSA-E04-S03 (Q-11) |
| Response | `schema_version`, `job_id`, `status` (`succeeded`/`failed` in v1), `output`, `error` | `succeeded` requires `output` and no `error`; `failed` requires `error` and no `output` | §7.2 |
| Output | `total_duration_s` (> 0), `scenes[]` (>= 1) | | newer SRS §7 |
| Scene | `index` (int >= 0), `duration_s` (> 0), `weight` (importance in (0, 1], US-SSA-E05-S03), `location`, `characters[]`, `actions[]`, `camera_cues[]` (>= 1; shot size, angle, movement, US-SSA-E04-S02), `style_cues[]` (>= 1, sorted, US-SSA-E04-S03), `seed` (0..2^32-1), `controlnet{type, strength}`, `lora{name, strength}`, `keyframes{start, end}`, `prompt` (1-600) | all required; ranges fit img-engine `GenerateRequest` | newer SRS §7, US-SSA-E05-S01 |
| Error | `code`, `message` | codes from the newer SRS §9 plus one per validation case (`docs/error-codes.md`) | §7.2, Q-1 |

Internal dataclasses *inf*: `Request(schema_version, job_id, text, language, seed, style_tags)`; `Scene` mirroring the scene fields.

## Views / queries
None (no database).

## Migration plan
Not applicable: no database. If a later story adds persistent job logs (G-10), this section gets a migration tool and plan.
