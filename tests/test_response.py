"""Tests for response building (US-SSA-E02-S01 failed envelope, SRS-A §7.2, §11.5)."""

import json

import pytest

from ssa.response import RESPONSE_SCHEMA_VERSION, build_failed, serialize


def test_builds_failed_response():
    assert build_failed("job-0001", "INVALID_JOB_ID", "/job_id: too short") == {
        "schema_version": RESPONSE_SCHEMA_VERSION,
        "job_id": "job-0001",
        "status": "failed",
        "error": {"code": "INVALID_JOB_ID", "message": "/job_id: too short"},
    }


def test_serializes_sorted_compact_utf8():
    text = serialize({"b": 1, "a": "Café"})
    assert text == '{"a":"Café","b":1}'
    assert json.loads(text) == {"a": "Café", "b": 1}


@pytest.mark.skip(reason="US-SSA-E01-S01 not implemented")
def test_builds_valid_succeeded_response():
    """US-SSA-E01-S01 I1 response validates."""


@pytest.mark.skip(reason="US-SSA-E05-S01 not implemented")
def test_contract_against_img_stub():
    """US-SSA-E05-S01 I2 contract vs image engine stub."""
