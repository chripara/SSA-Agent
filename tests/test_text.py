"""
>>> STORY-GUIDE  US-SSA-E02-S01, US-SSA-E03-S01 - test stubs
Purpose:       one stub per criterion; the implementing story replaces the skip with the real test.
Tests:         test_normalizes_text, test_splits_sentences
<<< STORY-GUIDE
"""

import pytest


@pytest.mark.skip(reason="US-SSA-E02-S01 not implemented")
def test_normalizes_text():
    """US-SSA-E02-S01 I3 NFC, Unix newlines, trailing whitespace."""


@pytest.mark.skip(reason="US-SSA-E03-S01 not implemented")
def test_splits_sentences():
    """US-SSA-E03-S01 C1 sentence rule."""
