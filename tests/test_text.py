"""Tests for text normalization (US-SSA-E02-S01, SRS-A §9.3)."""

import pytest

from ssa.text import normalize_text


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


@pytest.mark.skip(reason="US-SSA-E03-S01 not implemented")
def test_splits_sentences():
    """US-SSA-E03-S01 C1 sentence rule."""
