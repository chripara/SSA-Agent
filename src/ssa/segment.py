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

Scenery-based boundaries (US-SSA-E03-S02, SRS-A §8.1-8.3). After the starts are built:
  4. A slugline sentence (INT./EXT./I/E.) always starts a scene; if the model did not start one
     there, the scene gets the slugline as location ("KITCHEN - NIGHT, interior") and empty lists.
  5. Every other boundary is kept only when, compared with the previous scene: the location
     differs (inside one slugline block the slugline decides, so the location is the same;
     before the first slugline the labels are compared lowercase, without punctuation, spaces
     collapsed); a new character appears (names NFC and case-folded, §8.3; a name the model
     leaves out is not treated as an exit, because it cannot be told apart from an omission);
     or the model marked the scene's "change" as "action". Otherwise the scene is merged into
     the previous one: its sentences, new characters and actions are appended; location and
     prompt stay those of the first.
  The model gives labels, not confidences, so the location threshold tau_loc of §8.2 is the exact
  comparison of normalized labels. The merge runs left to right, so the same answer always gives
  the same scenes.

Long scripts (US-SSA-E02-S02) and chunk rules (US-SSA-E02-S03 I2): chunk() cuts the sentences
into consecutive chunks of at most MAX_CHUNK_WORDS words (greedy, in text order; a single longer
sentence is a chunk of its own), so the boundaries depend only on the text. Each chunk is one
model call with the sentences' global numbers. Sentences of a chunk before its first proposed
start continue the previous chunk's last scene; all starts are then merged in text order by the
rules above, so a chunk edge never creates a scene on its own. A failing chunk fails the whole run (no partial result).

Scene-start vote (SSA_SAMPLES, owner request after the golden runs): with samples = N > 1 each
chunk is asked N times with seeded bounded sampling (seeds seed .. seed+N-1, so a run repeats).
Each answer is checked and filtered as in step 1. A start is kept when more than half of the
answers propose it; its fields ("change", location, characters, actions, prompt) come from the
first answer that has it. If no start has a majority, the first answer's earliest start is kept,
so the first chunk still opens a scene. N is odd, so there are no ties. samples = 1 is one greedy
call, as before.
"""

import re
import unicodedata

from jsonschema import Draft202012Validator

from ssa import errors
from ssa.errors import SsaError

CHANGES = ["location", "characters", "action", "none"]
MAX_CHUNK_WORDS = 1500
_SLUGLINE = re.compile(r"^(INT\.?/EXT|EXT\.?/INT|I/E|INT|EXT)\.?\s+(.+)$")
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
                "required": [
                    "first_sentence",
                    "change",
                    "location",
                    "characters",
                    "actions",
                    "prompt",
                ],
                "properties": {
                    "first_sentence": {"type": "integer"},
                    "change": {"enum": CHANGES},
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
A new scene starts only when the place changes, when people enter or leave, or when the action
changes in kind (for example from talking to fighting). Do not start a scene for every action.
For each scene give:
- "first_sentence": the number of the sentence where the scene starts
- "change": what changed from the previous scene: "location", "characters", "action" or "none"
- "location": place, time of day, interior or exterior, for example "kitchen, night, interior"
- "characters": names of the people who appear (people only, no animals or objects)
- "actions": short phrases, one per visible action
- "prompt": one or two plain sentences that describe the image to draw
Return only the JSON.

SENTENCES:
{sentences}
"""


def segment(sentences: list[str], model, seed: int, samples: int = 1) -> list[dict]:
    """Group sentences into contiguous scene drafts with one model call per chunk (or a vote).

    Takes: sentences (list of str from text.split_sentences); model (object with
    generate_json(prompt, seed, schema[, sample])); seed (int, decoding seed); samples (odd int,
    answers per chunk for the vote; 1 = one greedy call).
    Returns: list of drafts {first_sentence, last_sentence, source_text, location, characters,
    actions, prompt}, in text order, covering every sentence once.
    Fails with: SsaError SEGMENTATION_FAILED (no sentences), MODEL_OUTPUT_INVALID (unusable answer).
    """
    if not sentences:
        raise SsaError(errors.SEGMENTATION_FAILED, "the script has no sentences to segment")
    by_start: dict[int, dict] = {}
    for first, last in chunk(sentences):
        numbered = "\n".join(f"[{i}] {sentences[i]}" for i in range(first, last + 1))
        prompt = PROMPT_TEMPLATE.format(sentences=numbered)
        if samples == 1:
            chunk_starts = _starts(model.generate_json(prompt, seed, SEGMENT_SCHEMA), first, last)
        else:
            answers = [
                _starts(
                    model.generate_json(prompt, seed + i, SEGMENT_SCHEMA, sample=True), first, last
                )
                for i in range(samples)
            ]
            chunk_starts = _vote(answers)
        if first == 0:
            chunk_starts[0] = chunk_starts.pop(min(chunk_starts))
        by_start.update(chunk_starts)
    for index, sentence in enumerate(sentences):
        heading = _SLUGLINE.match(sentence)
        if heading and index not in by_start:
            by_start[index] = _slugline_entry(heading)
    starts = sorted(by_start)
    ends = [nxt - 1 for nxt in starts[1:]] + [len(sentences) - 1]
    blocks = _slugline_blocks(sentences)
    drafts: list[dict] = []
    for start, end in zip(starts, ends, strict=True):
        entry = by_start[start]
        draft = {
            "first_sentence": 0 if not drafts else start,
            "last_sentence": end,
            "location": entry["location"].strip(),
            "characters": list(dict.fromkeys(_clean(entry["characters"]))),
            "actions": _clean(entry["actions"]),
            "prompt": entry["prompt"].strip(),
        }
        if (
            drafts
            and not _SLUGLINE.match(sentences[start])
            and not _changed(drafts[-1], draft, entry, blocks[start])
        ):
            _merge(drafts[-1], draft)
        else:
            draft["block"] = blocks[start]
            drafts.append(draft)
    for draft in drafts:
        del draft["block"]
        draft["source_text"] = " ".join(
            sentences[draft["first_sentence"] : draft["last_sentence"] + 1]
        )
    return drafts


def _starts(answer, first: int, last: int) -> dict[int, dict]:
    if not isinstance(answer, dict) or list(_VALIDATOR.iter_errors(answer)):
        raise SsaError(
            errors.MODEL_OUTPUT_INVALID,
            "local model answer does not match the segmentation shape",
        )
    starts: dict[int, dict] = {}
    for entry in sorted(answer["scenes"], key=lambda e: e["first_sentence"]):
        start = entry["first_sentence"]
        if first <= start <= last and start not in starts:
            starts[start] = entry
    if not starts:
        raise SsaError(
            errors.MODEL_OUTPUT_INVALID, "local model gave no scene start inside the text"
        )
    return starts


def _vote(answers: list[dict[int, dict]]) -> dict[int, dict]:
    kept: dict[int, dict] = {}
    for start in sorted({s for answer in answers for s in answer}):
        having = [answer[start] for answer in answers if start in answer]
        if 2 * len(having) > len(answers):
            kept[start] = having[0]
    if not kept:
        earliest = min(answers[0])
        kept[earliest] = answers[0][earliest]
    return kept


def chunk(sentences: list[str]) -> list[tuple[int, int]]:
    """Return (first, last) sentence numbers of consecutive chunks of at most MAX_CHUNK_WORDS words."""
    chunks: list[tuple[int, int]] = []
    first, words = 0, 0
    for index, sentence in enumerate(sentences):
        count = len(sentence.split())
        if index > first and words + count > MAX_CHUNK_WORDS:
            chunks.append((first, index - 1))
            first, words = index, 0
        words += count
    if sentences:
        chunks.append((first, len(sentences) - 1))
    return chunks


def _slugline_entry(heading: re.Match) -> dict:
    kind = "exterior" if heading.group(1).upper().startswith("EXT") else "interior"
    return {
        "change": "location",
        "location": f"{heading.group(2).strip()}, {kind}",
        "characters": [],
        "actions": [],
        "prompt": "",
    }


def _changed(previous: dict, current: dict, entry: dict, block: int) -> bool:
    if entry["change"] == "action":
        return True
    if block < 0 or previous["block"] != block:
        if _location_key(previous["location"]) != _location_key(current["location"]):
            return True
    return bool(set(_cast_key(current["characters"])) - set(_cast_key(previous["characters"])))


def _slugline_blocks(sentences: list[str]) -> list[int]:
    blocks, current = [], -1
    for index, sentence in enumerate(sentences):
        if _SLUGLINE.match(sentence):
            current = index
        blocks.append(current)
    return blocks


def _merge(previous: dict, current: dict) -> None:
    previous["last_sentence"] = current["last_sentence"]
    previous["characters"] = list(dict.fromkeys(previous["characters"] + current["characters"]))
    previous["actions"] = previous["actions"] + current["actions"]


def _location_key(label: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", label.casefold()).split())


def _cast_key(names: list[str]) -> list[str]:
    return sorted({unicodedata.normalize("NFC", name).casefold() for name in names})


def _clean(items: list[str]) -> list[str]:
    return [item.strip() for item in items if item.strip()]
