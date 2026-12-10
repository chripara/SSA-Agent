"""Tests for text normalization (US-SSA-E02-S01, SRS-A §9.3)."""

import pytest

from ssa.text import normalize_text, split_sentences


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Café", "Café"),
        ("line one\r\nline two\rline three", "line one\nline two\nline three"),
        ("trailing  \nspaces\t\t\nhere  ", "trailing\nspaces\nhere"),
        ("text\n\n\n", "text"),
        ("  indented\n\nkept blank line", "  indented\n\nkept blank line"),
        ("already clean", "already clean"),
    ],
    ids=[
        "nfc",
        "newlines",
        "trailing-whitespace",
        "trailing-blank-lines",
        "keeps-leading-and-inner",
        "unchanged",
    ],
)
def test_normalizes_text(raw, expected):
    assert normalize_text(raw) == expected


def test_normalization_is_idempotent():
    raw = "Café  \r\n\r\nend \n"
    assert normalize_text(normalize_text(raw)) == normalize_text(raw)


@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "INT. KITCHEN - NIGHT\nMara pours coffee. She waits!",
            ["INT. KITCHEN - NIGHT", "Mara pours coffee.", "She waits!"],
        ),
        ("Mr. Smith met Dr. Jones. They left.", ["Mr. Smith met Dr. Jones.", "They left."]),
        ('"Hi!" she said. Really?! Yes.', ['"Hi!" she said.', "Really?!", "Yes."]),
        ("TOMAS\nYou forgot breakfast again.\n\n", ["TOMAS", "You forgot breakfast again."]),
        ("No final dot", ["No final dot"]),
        ("", []),
    ],
)
def test_splits_sentences(text, expected):
    """US-SSA-E03-S01: fixed sentence rule (lines, end marks, abbreviations, lowercase continuation)."""
    assert split_sentences(text) == expected


def test_split_keeps_every_character_of_content():
    text = "EXT. SEA - NOON\nThe boat cuts through waves. Tomas hauls the net!"
    assert "".join(split_sentences(text)).replace(" ", "") == text.replace("\n", "").replace(
        " ", ""
    )
