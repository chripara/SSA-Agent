"""
>>> STORY-GUIDE  US-SSA-E02-S01, US-SSA-E03-S03 - test stubs
Purpose:       one stub per criterion; the implementing story replaces the skip with the real test.
Tests:         test_accepts_valid_request, test_rejects_invalid_request, test_rejects_boundary_override_field
<<< STORY-GUIDE
"""

import pytest


@pytest.mark.skip(reason="US-SSA-E02-S01 not implemented")
def test_accepts_valid_request():
    """US-SSA-E02-S01 I1 a valid request fixture is accepted."""


@pytest.mark.skip(reason="US-SSA-E02-S01 not implemented")
def test_rejects_invalid_request():
    """US-SSA-E02-S01 I2 each invalid case is rejected with its SRS-A code (parametrize)."""


@pytest.mark.skip(reason="US-SSA-E03-S03 not implemented")
def test_rejects_boundary_override_field():
    """US-SSA-E03-S03 I1 a boundary field is rejected."""
