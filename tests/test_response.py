"""
>>> STORY-GUIDE  US-SSA-E01-S01, US-SSA-E02-S01, US-SSA-E05-S01 - test stubs
Purpose:       one stub per criterion; the implementing story replaces the skip with the real test.
Tests:         test_builds_failed_response, test_builds_valid_succeeded_response, test_contract_against_img_stub
<<< STORY-GUIDE
"""

import pytest


@pytest.mark.skip(reason="US-SSA-E02-S01 not implemented")
def test_builds_failed_response():
    """US-SSA-E02-S01 failed envelope for rejected requests."""


@pytest.mark.skip(reason="US-SSA-E01-S01 not implemented")
def test_builds_valid_succeeded_response():
    """US-SSA-E01-S01 I1 response validates."""


@pytest.mark.skip(reason="US-SSA-E05-S01 not implemented")
def test_contract_against_img_stub():
    """US-SSA-E05-S01 I2 contract vs image engine stub."""
