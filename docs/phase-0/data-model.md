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
| Options | `language` (`en`), `determinism.seed` (int) | optional | §7.1 |
| Response | `schema_version`, `job_id`, `status` (`succeeded`/`failed` in v1), `output`, `error` | `succeeded` implies full scene list | §7.2, §10 |
| Scene | `scene_id`, `scene_order`, `duration_seconds`, `priority_weight`, `location`, `characters[]`, `actions`, `refined_visual_prompt`, `style_tags[]`, `camera_cues`, `seeds{strategy,value}`, `controlnet{}`, `lora[]`, `keyframes[]` | see story criteria | §7.2 |
| Error | `code`, `message` | codes from the newer SRS §9 plus one per validation case (`docs/error-codes.md`) | §7.2, Q-1 |

Internal dataclasses *inf*: `Request(schema_version, job_id, text, language, seed)`; `Scene` mirroring the scene fields.

## Views / queries
None (no database).

## Migration plan
Not applicable: no database. If a later story adds persistent job logs (G-10), this section gets a migration tool and plan.
