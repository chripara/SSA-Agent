"""
>>> STORY-GUIDE  US-SSA-E01-S01, US-SSA-E02-S03 - test stubs
Purpose:       one stub per criterion; the implementing story replaces the skip with the real test.
Tests:         test_reference_script_has_filled_scenes, test_no_partial_success
<<< STORY-GUIDE
"""

import pytest


@pytest.mark.skip(reason="US-SSA-E01-S01 not implemented")
def test_reference_script_has_filled_scenes():
    """US-SSA-E01-S01 I2."""


@pytest.mark.skip(reason="US-SSA-E02-S03 not implemented")
def test_no_partial_success():
    """US-SSA-E02-S03 I3."""
