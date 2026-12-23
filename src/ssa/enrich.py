"""
Scene enrichment.

Clear prompts (US-SSA-E04-S01): refine_prompt turns the model's draft prompt into a short, clear
prompt by fixed rules, with no extra model call:
  1. Start from the draft prompt; if empty, from "location: actions"; if empty, from the script passage.
  2. Remove repeated clauses (split at , ; .; compared case-insensitively) and doubled words.
  3. If the prompt does not name a character, show an action (a content word of the first action)
     or name the setting (a content word of the location's first part), put a lead sentence in
     front: "<characters> <first action> at the <setting>." with the parts that exist (when the
     first action already names a character, it is the subject and no names are put in front).
  4. Below MIN_WORDS words, append the script passage; still below, append FILLER.
  5. Cut to max_words(duration) words (duration bands, Q-10: under 5 s -> 25, under 15 s -> 40,
     else 60) and to 600 characters, at a word; end with a full stop.
Failure: nothing to build from (no prompt, location, action or passage) -> PROMPT_GENERATION_FAILED.

Camera direction (US-SSA-E04-S02): choose_camera gives every scene [shot size, angle, movement]
from ssa.vocab, by fixed rules on the scene's location, characters, actions and prompt:
  Shot size, first rule that applies:
    1. first scene, or the location differs from the previous scene (a cut) -> wide shot
       (establishing);
    2. a WIDE_WORDS cue -> wide shot; 3. a CLOSE_WORDS cue -> close-up;
    4. cast size: no character or three and more -> wide shot, one or two -> medium shot.
  Angle: a LOW_ANGLE_WORDS cue -> low angle; a HIGH_ANGLE_WORDS cue -> high angle; else the
    previous scene's angle at the same location; else eye-level angle.
  Movement: TRACKING_WORDS -> tracking camera; PANNING_WORDS -> panning camera; else static camera.
  Continuity at the same location (no cut): the shot size moves at most one step along
  SHOT_SIZES (a larger jump is reduced to one step towards the wanted size), and the angle
  changes only when the scene's own text asks for it.
check_camera verifies the vocabulary and the continuity rules; a violation is a defect and fails
with CAMERA_CONTINUITY_FAILED.

Style tags (US-SSA-E04-S03): style_tags gives every scene "cinematic", at most one time-of-day
tag (first match in vocab.TIME_CUES) and every place and weather tag of vocab.STYLE_CUES whose cue
word appears in the scene's location, actions or prompt. User tags (input.options.style_tags,
Q-11) are added to every scene and always kept; duplicates are removed and the list is sorted by
code point (SRS-A UC-04), so "user tags first" means precedence, not position.
"""

import re

from ssa import errors, vocab
from ssa.errors import SsaError

MIN_WORDS = 10
MAX_CHARS = 600
FILLER = "clear composition, natural light, cinematic still"
_DOUBLED = re.compile(r"\b(\w+)(\s+\1\b)+", re.IGNORECASE)
_CONTENT = re.compile(r"[^\W\d_]{4,}")


def max_words(seconds: float) -> int:
    """Return the prompt's upper word bound for a scene duration (Q-10 bands)."""
    if seconds < 5:
        return 25
    if seconds < 15:
        return 40
    return 60


def refine_prompt(draft: dict, seconds: float) -> str:
    """Return the clear prompt of one scene.

    Takes: draft (dict with prompt, location, characters, actions, source_text); seconds (float,
    the scene's duration).
    Returns: str of MIN_WORDS..max_words(seconds) words and at most 600 characters, ending with ".".
    Fails with: SsaError PROMPT_GENERATION_FAILED when there is nothing to build from.
    """
    location = draft["location"].strip()
    actions = [a for a in draft["actions"] if a.strip()]
    passage = draft["source_text"].strip()
    text = (
        draft["prompt"].strip()
        or ": ".join(p for p in (location, "; ".join(actions)) if p)
        or passage
    )
    if not text:
        raise SsaError(
            errors.PROMPT_GENERATION_FAILED, "scene has no prompt, location, action or text"
        )
    text = _dedupe(text)
    lead = _lead(text, draft["characters"], actions, location)
    if lead:
        text = f"{lead} {text}"
    if len(text.split()) < MIN_WORDS and passage:
        text = f"{text.rstrip('.')}. {passage}"
    if len(text.split()) < MIN_WORDS:
        text = f"{text.rstrip('.')}, {FILLER}"
    return _cut(text, max_words(seconds))


def _dedupe(text: str) -> str:
    text = _DOUBLED.sub(r"\1", text)
    seen: set[str] = set()
    sentences = []
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        clauses = []
        for clause in re.split(r"\s*[,;]\s*", sentence.strip()):
            key = clause.strip(" .!?").casefold()
            if key and key not in seen:
                seen.add(key)
                clauses.append(clause.strip())
        if clauses:
            sentences.append(", ".join(clauses))
    return " ".join(s if s.endswith((".", "!", "?")) else f"{s}." for s in sentences)


def _lead(text: str, characters: list[str], actions: list[str], location: str) -> str:
    lower = text.casefold()
    setting = location.split(",")[0].strip()
    has_subject = not characters or any(name.casefold() in lower for name in characters)
    action_words = _CONTENT.findall(actions[0].casefold()) if actions else []
    has_action = not action_words or any(word in lower for word in action_words)
    setting_words = _CONTENT.findall(setting.casefold())
    has_setting = not setting_words or any(word in lower for word in setting_words)
    if has_subject and has_action and has_setting:
        return ""
    action = actions[0].strip() if actions else ""
    names = [] if any(n.casefold() in action.casefold() for n in characters) else characters[:3]
    parts = [" and ".join(names), action]
    lead = " ".join(p for p in parts if p)
    if setting:
        lead = f"{lead} at the {setting}" if lead else f"At the {setting}"
    return lead[:1].upper() + lead[1:] + "."


def _cut(text: str, limit: int) -> str:
    words = text.split()[:limit]
    while len(" ".join(words)) > MAX_CHARS - 1:
        words.pop()
    return " ".join(words).rstrip(" ,;:.!?") + "."


def choose_camera(scenes: list[dict]) -> list[list[str]]:
    """Return the camera cues of every scene, in scene order.

    Takes: scenes (list of dicts with location, characters, actions, prompt), in story order.
    Returns: one [shot size, angle, movement] list per scene, values from ssa.vocab, continuity
    rules met (module docstring).
    Fails with: SsaError CAMERA_CONTINUITY_FAILED if the result breaks a rule (a defect).
    """
    cues: list[list[str]] = []
    for index, scene in enumerate(scenes):
        text = _scene_text(scene)
        continuous = index > 0 and _same_place(scenes[index - 1], scene)
        shot = _wanted_shot(scene, text, continuous)
        angle = _asked_angle(text)
        if continuous:
            shot = _one_step(cues[-1][0], shot)
            angle = angle or cues[-1][1]
        cues.append([shot, angle or "eye-level angle", _movement(text)])
    check_camera(scenes, cues)
    return cues


def check_camera(scenes: list[dict], cues: list[list[str]]) -> None:
    """Fail with CAMERA_CONTINUITY_FAILED unless cues fit the vocabulary and continuity rules."""
    if len(cues) != len(scenes):
        _camera_failed(f"{len(cues)} camera cue sets for {len(scenes)} scenes")
    for index, cue in enumerate(cues):
        if len(cue) != 3 or (
            cue[0] not in vocab.SHOT_SIZES
            or cue[1] not in vocab.ANGLES
            or cue[2] not in vocab.MOVES
        ):
            _camera_failed(f"scene {index}: cues outside the vocabulary: {cue}")
        if index == 0 or not _same_place(scenes[index - 1], scenes[index]):
            continue
        previous = cues[index - 1]
        step = vocab.SHOT_SIZES.index(cue[0]) - vocab.SHOT_SIZES.index(previous[0])
        if abs(step) > 1:
            _camera_failed(
                f"scene {index}: shot jumps from {previous[0]} to {cue[0]} without a cut"
            )
        if cue[1] != previous[1] and cue[1] != _asked_angle(_scene_text(scenes[index])):
            _camera_failed(f"scene {index}: angle changes to {cue[1]} without a cue in the text")


def _scene_text(scene: dict) -> str:
    return " ".join([*scene["actions"], scene["prompt"]]).casefold()


def _same_place(previous: dict, current: dict) -> bool:
    place = current["location"].strip().casefold()
    return bool(place) and place == previous["location"].strip().casefold()


def _has(text: str, words: tuple[str, ...]) -> bool:
    return any(re.search(rf"\b{re.escape(word)}\b", text) for word in words)


def _wanted_shot(scene: dict, text: str, continuous: bool) -> str:
    if not continuous or _has(text, vocab.WIDE_WORDS):
        return "wide shot"
    if _has(text, vocab.CLOSE_WORDS):
        return "close-up"
    return "medium shot" if 1 <= len(scene["characters"]) <= 2 else "wide shot"


def _asked_angle(text: str) -> str:
    if _has(text, vocab.LOW_ANGLE_WORDS):
        return "low angle"
    if _has(text, vocab.HIGH_ANGLE_WORDS):
        return "high angle"
    return ""


def _movement(text: str) -> str:
    if _has(text, vocab.TRACKING_WORDS):
        return "tracking camera"
    if _has(text, vocab.PANNING_WORDS):
        return "panning camera"
    return "static camera"


def _one_step(previous: str, wanted: str) -> str:
    start, goal = vocab.SHOT_SIZES.index(previous), vocab.SHOT_SIZES.index(wanted)
    return vocab.SHOT_SIZES[start + max(-1, min(1, goal - start))]


def _camera_failed(message: str) -> None:
    raise SsaError(errors.CAMERA_CONTINUITY_FAILED, message)


def style_tags(scene: dict, user_tags: list[str] | tuple[str, ...]) -> list[str]:
    """Return the scene's style tags: at least one, unique, sorted by code point.

    Takes: scene (dict with location, actions, prompt); user_tags (validated request tags).
    Returns: list[str] with "cinematic", derived tags from ssa.vocab and every user tag.
    """
    text = " ".join([scene["location"], *scene["actions"], scene["prompt"]]).casefold()
    tags = {"cinematic", *user_tags}
    for tag, cues in vocab.TIME_CUES:
        if _has(text, cues):
            tags.add(tag)
            break
    tags.update(tag for tag, cues in vocab.STYLE_CUES if _has(text, cues))
    return sorted(tags)
