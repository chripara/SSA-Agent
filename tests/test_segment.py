"""
>>> STORY-GUIDE  US-SSA-E03-S01, US-SSA-E03-S02 - test stubs
Purpose:       one stub per criterion; the implementing story replaces the skip with the real test.
Tests:         test_every_sentence_in_one_scene, test_golden_boundaries
<<< STORY-GUIDE
"""

import pytest


@pytest.mark.skip(reason="US-SSA-E03-S01 not implemented")
def test_every_sentence_in_one_scene():
    """US-SSA-E03-S01 I1."""


@pytest.mark.skip(reason="US-SSA-E03-S02 not implemented")
def test_golden_boundaries():
    """US-SSA-E03-S02 I2."""
