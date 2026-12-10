"""
>>> STORY-GUIDE  US-SSA-E01-S02 - test stubs
Purpose:       one stub per criterion; the implementing story replaces the skip with the real test.
Tests:         test_rejects_non_english_text, test_accepts_english_with_foreign_names
<<< STORY-GUIDE
"""

import pytest


@pytest.mark.skip(reason="US-SSA-E01-S02 not implemented")
def test_rejects_non_english_text():
    """US-SSA-E01-S02 I2."""


@pytest.mark.skip(reason="US-SSA-E01-S02 not implemented")
def test_accepts_english_with_foreign_names():
    """US-SSA-E01-S02 I3."""
