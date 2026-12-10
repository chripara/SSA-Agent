"""
English-only check for script text (US-SSA-E01-S02), offline and deterministic.

is_english(text) decides with two fixed rules, no model and no dependency:
1. Script share: letters outside the Latin script (Greek, Cyrillic, CJK, Arabic ...) above
   NON_LATIN_MAX of all letters -> not English.
2. Function words: in Latin-script text with at least MIN_WORDS words, count English function
   words and the function words of other common Latin-script languages (Spanish, French, German,
   Italian, Portuguese, Dutch). The text is English when English words are at least
   MIN_ENGLISH_SHARE of all words and outnumber every other language's count.
Shorter texts pass rule 2, because a few words cannot be judged reliably. Names and a short quote
in another language do not change the counts enough to fail an English text.
The request is rejected with NON_ENGLISH_TEXT by ssa.request; the language option keeps its own
code UNSUPPORTED_LANGUAGE.
"""

import re
import unicodedata

NON_LATIN_MAX = 0.2
MIN_WORDS = 12
MIN_ENGLISH_SHARE = 0.12

_WORD = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?")

ENGLISH = frozenset(
    "the a an and or but of to in on at by for with from into onto over under is are was were be "
    "been being has have had do does did not no he she it they we you i his her its their our your "
    "him them us me my this that these those there here what who whom which when where why how "
    "as if then than so up down out off all any some each every just very can could will would "
    "shall should may might must says said".split()
)
OTHER = {
    "spanish": frozenset(
        "el la los las un una unos unas y o pero de del al en con por para que se su sus es son está están le lo como muy ella él".split()
    ),
    "french": frozenset(
        "le la les un une des et ou mais de du au aux en dans avec par pour que qui se sa son ses est sont il elle lui ne pas".split()
    ),
    "german": frozenset(
        "der die das den dem des ein eine einen und oder aber von zu im mit durch für dass sich sein ihr ist sind er sie nicht auf".split()
    ),
    "italian": frozenset(
        "il lo la gli le un una e o ma di da del della in con per che si suo sua è sono lui lei non".split()
    ),
    "portuguese": frozenset(
        "o a os as um uma e ou mas de do da dos das em no na com por para que se seu sua é são ele ela não".split()
    ),
    "dutch": frozenset(
        "de het een en of maar van te in met door voor dat zich zijn haar is zijn hij zij niet op".split()
    ),
}


def is_english(text: str) -> bool:
    """Return True when the text is judged to be English.

    Takes: text (str, normalized script text).
    Returns: bool; pure and deterministic.
    """
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return True
    non_latin = sum(1 for c in letters if not _is_latin(c))
    if non_latin / len(letters) > NON_LATIN_MAX:
        return False
    words = [w.lower() for w in _WORD.findall(text)]
    if len(words) < MIN_WORDS:
        return True
    english = sum(1 for w in words if w in ENGLISH)
    others = max(sum(1 for w in words if w in vocab) for vocab in OTHER.values())
    return english / len(words) >= MIN_ENGLISH_SHARE and english > others


def _is_latin(char: str) -> bool:
    return unicodedata.name(char, "").startswith("LATIN")
