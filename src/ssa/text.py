"""
Text helpers applied to the script before any processing.

normalize_text implements the fixed normalization of SRS-A §9.3, so that two scripts that differ
only in encoding details are treated as the same script (US-SSA-E02-S01, needed by E06-S02).

split_sentences cuts normalized text into the sentences that segmentation assigns to scenes
(US-SSA-E03-S01). Rule, fixed and deterministic:
  1. Every non-empty line is split on its own, so a slugline ("INT. KITCHEN - NIGHT"), a
     character cue ("TOMAS") or a line of dialogue is never joined with the next line.
  2. Inside a line, a sentence ends at ".", "!" or "?" (one or more, with closing quotes or
     brackets) followed by whitespace, unless the word before the dot is in ABBREVIATIONS
     ("Mr.", "Dr.", "INT.", "EXT." ...) or the next word starts with a lowercase letter
     ('"Hi!" she said.' stays one sentence).
  3. Pieces are stripped; empty pieces are dropped.
"""

import re
import unicodedata

ABBREVIATIONS = frozenset(
    "mr mrs ms dr st jr sr prof vs etc int ext i/e e.g i.e no vol fig approx".split()
)
_END = re.compile(r"[.!?]+[\"'\u201d\u2019)\]]*\s+")


def normalize_text(text: str) -> str:
    """Return the normalized form of a script text.

    Does: applies the fixed normalization of SRS-A §9.3; pure, idempotent.
    Takes: text (str), any Unicode text.
    Returns: str. How it works:
      1. Unicode NFC composition ("e" + combining acute -> "é").
      2. CRLF and lone CR become LF.
      3. Trailing whitespace (any Unicode whitespace) is removed from every line.
      4. Trailing empty lines are removed, so no final newline is kept.
    Leading whitespace and blank lines inside the text are kept. An all-whitespace text becomes "".
    """
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]
    return "\n".join(lines).rstrip("\n")


def split_sentences(text: str) -> list[str]:
    """Return the sentences of a normalized text in order.

    Takes: text (str, output of normalize_text).
    Returns: list of non-empty stripped str; pure and deterministic (rule in the module header).
    """
    sentences = []
    for line in text.split("\n"):
        start = 0
        for match in _END.finditer(line):
            before = line[start : match.start()].split()
            word = before[-1].lower() if before else ""
            if word in ABBREVIATIONS and match.group().strip() == ".":
                continue
            if match.end() < len(line) and line[match.end()].islower():
                continue
            sentences.append(line[start : match.end()].strip())
            start = match.end()
        sentences.append(line[start:].strip())
    return [sentence for sentence in sentences if sentence]
