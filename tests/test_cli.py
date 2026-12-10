"""
>>> STORY-GUIDE  US-SSA-E01-S01, US-SSA-E02-S01, US-SSA-E06-S03 - test stubs
Purpose:       one stub per criterion; the implementing story replaces the skip with the real test.
Tests:         test_failed_response_for_invalid_request, test_prints_succeeded_response, test_stdout_is_only_json
<<< STORY-GUIDE
"""

import pytest


@pytest.mark.skip(reason="US-SSA-E02-S01 not implemented")
def test_failed_response_for_invalid_request():
    """US-SSA-E02-S01 I2 CLI prints failed response, exit 2."""


@pytest.mark.skip(reason="US-SSA-E01-S01 not implemented")
def test_prints_succeeded_response():
    """US-SSA-E01-S01 C1 end to end."""


@pytest.mark.skip(reason="US-SSA-E06-S03 not implemented")
def test_stdout_is_only_json():
    """US-SSA-E06-S03 I1 JSON-only stdout."""
