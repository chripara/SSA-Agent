"""
Run one analysis: script text -> sentences -> scenes -> succeeded response.

The text is split into sentences (ssa.text.split_sentences) and grouped into contiguous scenes by
one local model call (ssa.segment.segment, US-SSA-E03-S01), which also returns location,
characters, actions and a draft prompt per scene. Each draft prompt is made clear by fixed rules
(ssa.enrich.refine_prompt, US-SSA-E04-S01): no repeats, subject/action/setting present, 10 words
up to a duration-band limit, at most 600 characters. Every
other scene field is filled by a fixed rule (US-SSA-E01-S01 thin slice):
- duration_s and total_duration_s: ssa.durations (US-SSA-E05-S02): proportional to the words of
  each scene's passage, floor 2 s, exact sum in milliseconds.
- weight: importance in (0,1] by ssa.weights (US-SSA-E05-S03).
- seed: master seed (ssa.determinism.master_seed: request seed, or HMAC of job_id with
  SSA_SEED_SECRET) + scene index, modulo 2^32; the model call uses the master seed modulo 2^32.
- camera_cues: [shot size, angle, movement] by ssa.enrich.choose_camera (US-SSA-E04-S02).
- style_cues: sorted style tags with the request's user tags, ssa.enrich.style_tags
  (US-SSA-E04-S03).
- controlnet and lora present
  with null values; keyframes from the first and last action.
- source_span: first and last sentence number of the scene (Q-8), so coverage is visible.
The prompt template is versioned (TEMPLATE_VERSION, logged per run, SRS-A §9.5); change it
whenever ssa.segment.PROMPT_TEMPLATE or SEGMENT_SCHEMA changes. The response is validated by ssa.response
before it is returned.

Single full pass (US-SSA-E02-S03): one request returns the whole scene list. Before the response
is built, the scenes must cover sentences 0..n-1 exactly once and in order (no gap, overlap or
reordering); otherwise the run fails with SEGMENTATION_FAILED and no partial result is returned.
"""

import logging

from ssa import determinism, errors
from ssa.config import load_settings
from ssa.durations import durations
from ssa.enrich import choose_camera, refine_prompt, style_tags
from ssa.errors import SsaError
from ssa.llm import LocalModel
from ssa.response import build_succeeded
from ssa.segment import segment
from ssa.text import split_sentences
from ssa.weights import weights

logger = logging.getLogger(__name__)

TEMPLATE_VERSION = "segment-v2"
SEED_SPACE = 2**32


def analyze(request, model=None) -> dict:
    """Analyze one validated request and return the succeeded response.

    Does: splits the text into sentences, segments them with one model call, fills the remaining
    fields by the module's fixed rules and validates the response; no other side effects.
    Takes: request (ssa.request.Request, text already normalized); model (object with
    generate_json(prompt, seed, schema) -> dict; None builds ssa.llm.LocalModel from the
    environment settings).
    Returns: the succeeded response dict (schema-valid).
    Fails with: SsaError from settings and the model (MODEL_NOT_CONFIGURED, REMOTE_LLM_NOT_ALLOWED,
    INVALID_CONFIG, MODEL_NOT_FOUND, MODEL_INFERENCE_FAILED), DETERMINISM_CONFIG_INVALID (no
    request seed and no valid SSA_SEED_SECRET), SEGMENTATION_FAILED and MODEL_OUTPUT_INVALID from
    ssa.segment, PROMPT_GENERATION_FAILED and CAMERA_CONTINUITY_FAILED from ssa.enrich,
    SCHEMA_VALIDATION_FAILED from the response check.
    """
    secret = None if request.seed is not None else determinism.load_seed_secret()
    base_seed = determinism.master_seed(request.seed, request.job_id, secret) % SEED_SPACE
    samples = 1
    if model is None:
        settings = load_settings()
        model, samples = LocalModel(settings), settings.samples
    logger.info(
        "analyze job_id=%s template_version=%s samples=%d",
        request.job_id,
        TEMPLATE_VERSION,
        samples,
    )
    sentences = split_sentences(request.text)
    drafts = segment(sentences, model, base_seed, samples)
    _check_full_coverage(drafts, len(sentences))
    per_scene, total = durations([len(draft["source_text"].split()) for draft in drafts])
    for draft, seconds in zip(drafts, per_scene, strict=True):
        draft["prompt"] = refine_prompt(draft, seconds)
    cameras = choose_camera(drafts)
    for draft in drafts:
        draft["style_cues"] = style_tags(draft, request.style_tags)
    scenes = [
        _scene(index, draft, base_seed, seconds, camera, weight)
        for index, (draft, seconds, camera, weight) in enumerate(
            zip(drafts, per_scene, cameras, weights(drafts), strict=True)
        )
    ]
    return build_succeeded(request, scenes, total)


def _check_full_coverage(drafts: list[dict], count: int) -> None:
    expected = 0
    for draft in drafts:
        if draft["first_sentence"] != expected or draft["last_sentence"] < expected:
            break
        expected = draft["last_sentence"] + 1
    else:
        if expected == count:
            return
    raise SsaError(
        errors.SEGMENTATION_FAILED,
        f"scenes do not cover sentences 0..{count - 1} exactly once; no partial result is returned",
    )


def _scene(
    index: int, draft: dict, base_seed: int, seconds: float, camera: list[str], weight: float
) -> dict:
    first = draft["actions"][0] if draft["actions"] else draft["prompt"]
    last = draft["actions"][-1] if draft["actions"] else draft["prompt"]
    return {
        "index": index,
        "duration_s": seconds,
        "weight": weight,
        "location": draft["location"],
        "characters": draft["characters"],
        "actions": draft["actions"],
        "camera_cues": camera,
        "style_cues": draft["style_cues"],
        "seed": (base_seed + index) % SEED_SPACE,
        "controlnet": {"type": None, "strength": None},
        "lora": {"name": None, "strength": None},
        "keyframes": {"start": first, "end": last},
        "prompt": draft["prompt"],
        "source_span": {
            "first_sentence": draft["first_sentence"],
            "last_sentence": draft["last_sentence"],
        },
    }
