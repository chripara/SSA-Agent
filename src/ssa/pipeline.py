"""
Run one analysis: script text -> scenes -> succeeded response (US-SSA-E01-S01 thin slice).

One call to the local model (ssa.llm) returns scene drafts: location, characters, actions, prompt
and the passage of the script each scene covers, constrained by DRAFT_SCHEMA. The drafts are
cleaned (trimmed, blanks and duplicate characters dropped, prompt cut to 600 characters at a word)
and every other scene field is filled by a fixed rule:
- duration_s: words of the passage / WORDS_PER_SECOND, at least MIN_SCENE_S (Q-13 defaults);
  total_duration_s is the sum. US-SSA-E05-S02 replaces this.
- weight: 1.0 for every scene. US-SSA-E05-S03 replaces this.
- seed: master seed (ssa.determinism.master_seed: request seed, or HMAC of job_id with
  SSA_SEED_SECRET) + scene index, modulo 2^32; the model call uses the master seed modulo 2^32.
- camera_cues and style_cues empty (US-SSA-E04-S02, US-SSA-E04-S03); controlnet and lora present
  with null values; keyframes from the first and last action.
The prompt template is versioned (TEMPLATE_VERSION, logged per run, SRS-A §9.5); change it
whenever PROMPT_TEMPLATE or DRAFT_SCHEMA changes. The response is validated by ssa.response
before it is returned. Scene boundaries are the model's
choice for now; US-SSA-E03-S01/S02 bring the boundary rules.

>>> STORY-GUIDE  US-SSA-E02-S03 - Single full pass
Purpose:       return succeeded only with the complete scene list; otherwise failed.
Build:         status rule and check that every sentence is covered.
Contract:      -
Pattern:       plain module functions (architecture.md).
Collaborates:  segment.py
Tests:         tests/test_pipeline.py::test_no_partial_success
Assumptions:   -
<<< STORY-GUIDE
"""

import logging

from jsonschema import Draft202012Validator

from ssa import determinism, errors
from ssa.config import load_settings
from ssa.errors import SsaError
from ssa.llm import LocalModel
from ssa.response import build_succeeded

logger = logging.getLogger(__name__)

TEMPLATE_VERSION = "scenes-v1"
WORDS_PER_SECOND = 2.5
MIN_SCENE_S = 2.0
MAX_PROMPT_CHARS = 600
SEED_SPACE = 2**32

_TEXT = {"type": "string"}
_TEXT_LIST = {"type": "array", "items": _TEXT}
DRAFT_SCHEMA = {
    "type": "object",
    "required": ["scenes"],
    "properties": {
        "scenes": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["location", "characters", "actions", "prompt", "source_text"],
                "properties": {
                    "location": _TEXT,
                    "characters": _TEXT_LIST,
                    "actions": _TEXT_LIST,
                    "prompt": _TEXT,
                    "source_text": _TEXT,
                },
            },
        }
    },
}
_DRAFT_VALIDATOR = Draft202012Validator(DRAFT_SCHEMA)

PROMPT_TEMPLATE = """You split a film script into scenes for an image generator.
Read the script and return JSON with a "scenes" array, in script order. A new scene starts when
the place, the time or the group of people changes. For each scene give:
- "location": place, time of day, interior or exterior, for example "kitchen, night, interior"
- "characters": names of the people who appear (people only, no animals or objects)
- "actions": short phrases, one per visible action
- "prompt": one or two plain sentences that describe the image to draw
- "source_text": the exact script text the scene covers
Return only the JSON.

SCRIPT:
{text}
"""


def analyze(request, model=None) -> dict:
    """Analyze one validated request and return the succeeded response.

    Does: asks the local model for scene drafts once, fills the remaining fields by the module's
    fixed rules and validates the response; no other side effects.
    Takes: request (ssa.request.Request, text already normalized); model (object with
    generate_json(prompt, seed, schema) -> dict; None builds ssa.llm.LocalModel from the
    environment settings).
    Returns: the succeeded response dict (schema-valid).
    Fails with: SsaError from settings and the model (MODEL_NOT_CONFIGURED, REMOTE_LLM_NOT_ALLOWED,
    INVALID_CONFIG, MODEL_NOT_FOUND, MODEL_INFERENCE_FAILED), DETERMINISM_CONFIG_INVALID (no
    request seed and no valid SSA_SEED_SECRET), MODEL_OUTPUT_INVALID when the answer
    has no usable scene, SCHEMA_VALIDATION_FAILED from the response check.
    """
    secret = None if request.seed is not None else determinism.load_seed_secret()
    base_seed = determinism.master_seed(request.seed, request.job_id, secret) % SEED_SPACE
    if model is None:
        model = LocalModel(load_settings())
    logger.info("analyze job_id=%s template_version=%s", request.job_id, TEMPLATE_VERSION)
    answer = model.generate_json(PROMPT_TEMPLATE.format(text=request.text), base_seed, DRAFT_SCHEMA)
    drafts = _clean_drafts(answer)
    scenes = [_scene(index, draft, base_seed) for index, draft in enumerate(drafts)]
    total = round(sum(scene["duration_s"] for scene in scenes), 3)
    return build_succeeded(request, scenes, total)


def _clean_drafts(answer) -> list[dict]:
    if not isinstance(answer, dict) or list(_DRAFT_VALIDATOR.iter_errors(answer)):
        raise SsaError(
            errors.MODEL_OUTPUT_INVALID, "local model answer does not match the scene draft shape"
        )
    drafts = []
    for raw in answer["scenes"]:
        draft = {
            "location": raw["location"].strip(),
            "characters": _unique(_clean_list(raw["characters"])),
            "actions": _clean_list(raw["actions"]),
            "prompt": raw["prompt"].strip(),
            "source_text": raw["source_text"].strip(),
        }
        if not draft["prompt"]:
            draft["prompt"] = _fallback_prompt(draft)
        if not draft["prompt"]:
            raise SsaError(
                errors.MODEL_OUTPUT_INVALID, "local model returned a scene with no content"
            )
        draft["prompt"] = _cut(draft["prompt"], MAX_PROMPT_CHARS)
        drafts.append(draft)
    return drafts


def _scene(index: int, draft: dict, base_seed: int) -> dict:
    words = len((draft["source_text"] or draft["prompt"]).split())
    first = draft["actions"][0] if draft["actions"] else draft["prompt"]
    last = draft["actions"][-1] if draft["actions"] else draft["prompt"]
    return {
        "index": index,
        "duration_s": round(max(MIN_SCENE_S, words / WORDS_PER_SECOND), 3),
        "weight": 1.0,
        "location": draft["location"],
        "characters": draft["characters"],
        "actions": draft["actions"],
        "camera_cues": [],
        "style_cues": [],
        "seed": (base_seed + index) % SEED_SPACE,
        "controlnet": {"type": None, "strength": None},
        "lora": {"name": None, "strength": None},
        "keyframes": {"start": first, "end": last},
        "prompt": draft["prompt"],
    }


def _clean_list(items: list[str]) -> list[str]:
    return [item.strip() for item in items if item.strip()]


def _unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


def _fallback_prompt(draft: dict) -> str:
    actions = "; ".join(draft["actions"])
    return ": ".join(part for part in (draft["location"], actions) if part)


def _cut(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    cut = text[: limit + 1].rsplit(" ", 1)[0].rstrip()
    return cut or text[:limit]
