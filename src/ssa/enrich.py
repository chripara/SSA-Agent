"""
Scene enrichment.

Clear prompts (US-SSA-E04-S01): refine_prompt turns the model's draft prompt into a short, clear
prompt by fixed rules, with no extra model call:
  1. Start from the draft prompt; if empty, from "location: actions"; if empty, from the script passage.
  2. Remove repeated clauses (split at , ; .; compared case-insensitively) and doubled words.
  3. If the prompt does not name a character, show an action (a content word of the first action)
     or name the setting (a content word of the location's first part), put a lead sentence in
     front: "<characters> <first action> at the <setting>." with the parts that exist (a name
     the first action already contains is not repeated).
  4. Below MIN_WORDS words, append the script passage; still below, append FILLER.
  5. Cut to max_words(duration) words (duration bands, Q-10: under 5 s -> 25, under 15 s -> 40,
     else 60) and to 600 characters, at a word; end with a full stop.
Failure: nothing to build from (no prompt, location, action or passage) -> PROMPT_GENERATION_FAILED.

>>> STORY-GUIDE  US-SSA-E04-S02 - Camera direction
Purpose:       choose shot type and angle with continuity.
Build:         choose_camera(scenes) -> list[str].
Contract:      vocabulary from vocab.py; priority order documented; CAMERA_CONTINUITY_FAILED.
Pattern:       plain module functions (architecture.md).
Collaborates:  vocab.py
Tests:         tests/test_enrich.py
Assumptions:   Q-1 (string vs array)
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E04-S03 - Style tags per scene
Purpose:       give every scene >= 1 sorted style tag.
Build:         style_tags(scene, user_tags) -> list[str].
Contract:      sorted by code point; user tag rule per Q-11.
Pattern:       plain module functions (architecture.md).
Collaborates:  vocab.py
Tests:         tests/test_enrich.py
Assumptions:   Q-11
<<< STORY-GUIDE
"""

import re

from ssa import errors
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
    names = [n for n in characters[:3] if n.casefold() not in action.casefold()]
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
