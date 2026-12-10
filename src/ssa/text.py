"""
Text helpers applied to the script before any processing.

normalize_text implements the fixed normalization of SRS-A §9.3, so that two scripts that differ
only in encoding details are treated as the same script (US-SSA-E02-S01, needed by E06-S02).

>>> STORY-GUIDE  US-SSA-E03-S01 - Variable scene count
Purpose:       split normalized text into sentences so every sentence can be assigned to a scene.
Build:         split_sentences(text) -> list[str].
Contract:      deterministic rule (punctuation . ! ? followed by space or newline, abbreviations list), documented in the summary header.
Pattern:       pure function.
Collaborates:  segment.py.
Tests:         tests/test_text.py::test_splits_sentences.
Assumptions:   Q-8 (source_span).
<<< STORY-GUIDE
"""

import unicodedata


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
    raise NotImplementedError("US-SSA-E03-S01")
