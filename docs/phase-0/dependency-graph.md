# Dependency graph

**Summary**
- The stories declare no dependencies; all edges below are discovered from shared files and data (requirements review §4.2).
- The input contract (E02-S01) and the response shapes (E05-S01) come first because every other story reads or produces them.
- No cycles. Build is sequential; "parallel-safe" only marks stories that touch disjoint files.

## Story graph
```mermaid
graph TD
  E02S01[E02-S01 input contract] --> E05S01[E05-S01 schema fields]
  E02S01 --> E01S02[E01-S02 English only]
  E02S01 --> E03S03[E03-S03 no overrides]
  E05S01 --> E01S01[E01-S01 thin slice]
  E01S03[E01-S03 local LLM] --> E01S01
  E01S01 --> E06S02[E06-S02 determinism]
  E01S01 --> E03S01[E03-S01 scene count]
  E03S01 --> E03S02[E03-S02 boundaries]
  E03S02 --> E02S03[E02-S03 single pass]
  E02S03 --> E02S02[E02-S02 long scripts]
  E03S01 --> E05S02[E05-S02 durations]
  E01S01 --> E04S01[E04-S01 clarity]
  E04S01 --> E04S02[E04-S02 camera]
  E04S01 --> E04S03[E04-S03 style tags]
  E03S02 --> E05S03[E05-S03 weights]
  E01S01 --> E06S03[E06-S03 JSON-only]
  E02S02 --> E06S01[E06-S01 efficiency]
```

## Component graph
```mermaid
graph LR
  cli --> request --> text
  request --> errors
  cli --> pipeline --> segment --> llm
  segment --> text
  pipeline --> enrich --> llm
  enrich --> vocab
  pipeline --> durations
  pipeline --> weights
  pipeline --> determinism
  pipeline --> response --> errors
  llm --> config
```

## Build order
| Order | Story | Title | Depends on | Reason | Parallel-safe | Status |
|---|---|---|---|---|---|---|
| 1 | US-SSA-E02-S01 | JSON input contract | - | walking skeleton: CLI in, validated request, JSON error out | no | in-review |
| 2 | US-SSA-E05-S01 | Schema fields | E02-S01 | foundation: response shapes | no | in-review |
| 3 | US-SSA-E01-S03 | Local LLM only | - | foundation: model adapter | yes | in-review |
| 4 | US-SSA-E01-S01 | Scene list + prompts | E05-S01, E01-S03 | first end-to-end result | no | in-review |
| 5 | US-SSA-E06-S02 | Determinism | E01-S01 | risk: harness needed by all later stories | no | in-review |
| 6 | US-SSA-E01-S02 | English only | E02-S01 | value: input rule | yes | in-review |
| 7 | US-SSA-E03-S03 | No manual overrides | E02-S01 | constraint test | yes | in-review |
| 8 | US-SSA-E03-S01 | Variable scene count | E01-S01 | core | no | in-review |
| 9 | US-SSA-E03-S02 | Scenery-based boundaries | E03-S01 | core, risk | no | in-review |
| 10 | US-SSA-E02-S03 | Single full pass | E03-S02 | constraint | no | in-review |
| 11 | US-SSA-E02-S02 | Long scripts | E02-S03 | risk | no | in-review |
| 12 | US-SSA-E05-S02 | Durations | E03-S01 | value | yes | in-review |
| 13 | US-SSA-E04-S01 | Clarity over density | E01-S01 | value | no | in-review |
| 14 | US-SSA-E04-S02 | Camera direction | E04-S01 | value | no | in-review |
| 15 | US-SSA-E04-S03 | Style tags | E04-S01 | value | no | in-review |
| 16 | US-SSA-E05-S03 | Priority weights | E03-S02 | value | yes | in-review |
| 17 | US-SSA-E06-S03 | JSON-only I/O | E01-S01 | constraint | yes | in-review |
| 18 | US-SSA-E06-S01 | Efficiency | E02-S02 | measure last | no | in-review |
| - | US-SSA-E07-S01, S02 | Deferred | - | out of v1 | - | deferred |

This order differs from `priority_weight` (E03-S01 is 98 but needs the contract, 91). See Q-2.
