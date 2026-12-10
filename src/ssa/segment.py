"""
Segmentation: sentences -> contiguous scene drafts (US-SSA-E03-S01).

The local model reads the numbered sentences once and proposes where scenes start
("first_sentence") with the location, characters, actions and a prompt for each scene. The model
never decides coverage; the code does:
  1. Keep starts inside [0, n), sort them, keep the first entry for a repeated start.
  2. The first kept start becomes 0, so the opening sentences always belong to a scene.
  3. Scene k covers first_sentence_k .. first_sentence_(k+1) - 1; the last scene ends at n - 1.
So every sentence is in exactly one scene, scenes are in text order, and there is no cap on their
number. Drafts carry first_sentence, last_sentence, source_text (the sentences joined by spaces)
and the cleaned model fields (strings trimmed, blank and repeated names dropped).
Failures: no sentences -> SEGMENTATION_FAILED; answer not in SEGMENT_SCHEMA shape or no start
inside the text -> MODEL_OUTPUT_INVALID.

>>> STORY-GUIDE  US-SSA-E03-S02 - Scenery-based boundaries
Purpose:       start a scene on location, character-set or action-context change (SRS-A §8.1-8.3).
Build:         boundary rule with deterministic tie-break.
Contract:      -
Pattern:       plain module functions (architecture.md).
Collaborates:  llm.py
Tests:         tests/test_segment.py::test_golden_boundaries
Assumptions:   Q-9
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E02-S02 - Long scripts supported
Purpose:       deterministic internal chunking when the text exceeds the model context.
Build:         chunk and merge with fixed boundaries.
Contract:      -
Pattern:       plain module functions (architecture.md).
Collaborates:  llm.py
Tests:         tests/test_long_scripts.py
Assumptions:   Q-6
<<< STORY-GUIDE
"""

from jsonschema import Draft202012Validator

from ssa import errors
from ssa.errors import SsaError

_TEXT = {"type": "string"}
_TEXT_LIST = {"type": "array", "items": _TEXT}
SEGMENT_SCHEMA = {
    "type": "object",
    "required": ["scenes"],
    "properties": {
        "scenes": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["first_sentence", "location", "characters", "actions", "prompt"],
                "properties": {
                    "first_sentence": {"type": "integer"},
                    "location": _TEXT,
                    "characters": _TEXT_LIST,
                    "actions": _TEXT_LIST,
                    "prompt": _TEXT,
                },
            },
        }
    },
}
_VALIDATOR = Draft202012Validator(SEGMENT_SCHEMA)

PROMPT_TEMPLATE = """You split a film script into scenes for an image generator.
The script is given as numbered sentences. Return JSON with a "scenes" array in script order.
A new scene starts when the place, the time or the group of people changes.
For each scene give:
- "first_sentence": the number of the sentence where the scene starts
- "location": place, time of day, interior or exterior, for example "kitchen, night, interior"
- "characters": names of the people who appear (people only, no animals or objects)
- "actions": short phrases, one per visible action
- "prompt": one or two plain sentences that describe the image to draw
Return only the JSON.

SENTENCES:
{sentences}
"""


def segment(sentences: list[str], model, seed: int) -> list[dict]:
    """Group sentences into contiguous scene drafts with one model call.

    Takes: sentences (list of str from text.split_sentences); model (object with
    generate_json(prompt, seed, schema)); seed (int, decoding seed).
    Returns: list of drafts {first_sentence, last_sentence, source_text, location, characters,
    actions, prompt}, in text order, covering every sentence once.
    Fails with: SsaError SEGMENTATION_FAILED (no sentences), MODEL_OUTPUT_INVALID (unusable answer).
    """
    if not sentences:
        raise SsaError(errors.SEGMENTATION_FAILED, "the script has no sentences to segment")
    numbered = "\n".join(f"[{i}] {sentence}" for i, sentence in enumerate(sentences))
    answer = model.generate_json(PROMPT_TEMPLATE.format(sentences=numbered), seed, SEGMENT_SCHEMA)
    if not isinstance(answer, dict) or list(_VALIDATOR.iter_errors(answer)):
        raise SsaError(
            errors.MODEL_OUTPUT_INVALID, "local model answer does not match the segmentation shape"
        )
    by_start: dict[int, dict] = {}
    for entry in sorted(answer["scenes"], key=lambda e: e["first_sentence"]):
        start = entry["first_sentence"]
        if 0 <= start < len(sentences) and start not in by_start:
            by_start[start] = entry
    if not by_start:
        raise SsaError(
            errors.MODEL_OUTPUT_INVALID, "local model gave no scene start inside the text"
        )
    starts = sorted(by_start)
    ends = [nxt - 1 for nxt in starts[1:]] + [len(sentences) - 1]
    drafts = []
    for k, (start, end) in enumerate(zip(starts, ends, strict=True)):
        entry = by_start[start]
        first = 0 if k == 0 else start
        drafts.append(
            {
                "first_sentence": first,
                "last_sentence": end,
                "source_text": " ".join(sentences[first : end + 1]),
                "location": entry["location"].strip(),
                "characters": list(dict.fromkeys(_clean(entry["characters"]))),
                "actions": _clean(entry["actions"]),
                "prompt": entry["prompt"].strip(),
            }
        )
    return drafts


def _clean(items: list[str]) -> list[str]:
    return [item.strip() for item in items if item.strip()]
