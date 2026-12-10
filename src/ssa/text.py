"""
>>> STORY-GUIDE  US-SSA-E02-S01 - JSON input contract
Purpose:       one fixed text normalization used before any processing, so inputs that differ only in encoding details give the same result (SRS-A §9.3).
Build:         normalize_text(text) -> str.
Contract:      normalize_text(text: str) -> str. Steps: Unicode NFC; CRLF and CR -> LF; strip trailing whitespace on every line; strip trailing blank lines (final newline optional per §9.3, so none is kept).
Pattern:       pure function, no state.
Collaborates:  called by request.py; later by segment.py.
Tests:         tests/test_text.py::test_normalizes_text.
Assumptions:   leading whitespace and blank lines inside the text are kept (only trailing whitespace is named in §9.3).
<<< STORY-GUIDE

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


def normalize_text(text: str) -> str:
    raise NotImplementedError("US-SSA-E02-S01")


def split_sentences(text: str) -> list[str]:
    raise NotImplementedError("US-SSA-E03-S01")
