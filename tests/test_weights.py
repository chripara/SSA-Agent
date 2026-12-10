"""Tests for priority weights (US-SSA-E05-S03, Q-14: importance in (0,1])."""

import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from ssa.weights import MIN_WEIGHT, weights

SCHEMA = json.loads(
    (Path(__file__).parents[1] / "src/ssa/schemas/response.schema.json").read_text(encoding="utf-8")
)


def scene(words, characters=(), actions=()):
    return {
        "source_text": " ".join(["word"] * words),
        "characters": list(characters),
        "actions": list(actions),
    }


def test_weights_in_range():
    """US-SSA-E05-S03 C1, I1: every weight is in (0,1] and the most important scene is 1.0."""
    result = weights([scene(3), scene(40, ["A", "B"], ["x", "y", "z"]), scene(1), scene(0)])
    assert all(0 < w <= 1 for w in result)
    assert max(result) == 1.0


def test_obvious_fixture_orders_scenes_by_importance():
    """US-SSA-E05-S03 I2: a long scene with people and actions outweighs a short empty one."""
    long_busy = scene(120, ["Nadia", "Tomas", "Ava"], ["fights", "falls", "rises"])
    short_empty = scene(6)
    medium = scene(40, ["Nadia"], ["walks"])
    result = weights([short_empty, long_busy, medium])
    assert result[1] == 1.0
    assert result[0] < result[2] < result[1]
    assert result == [0.0071, 1.0, 0.1429]  # raw 6, 840, 120


def test_equal_scenes_get_equal_weights():
    assert weights([scene(10, ["A"]), scene(10, ["A"])]) == [1.0, 1.0]


def test_empty_scenes_get_full_weight():
    assert weights([scene(0), scene(0)]) == [1.0, 1.0]


def test_tiny_scene_keeps_a_positive_weight():
    result = weights([scene(1), scene(100000, ["A", "B", "C"], ["a", "b", "c"])])
    assert result[0] == MIN_WEIGHT


@pytest.mark.parametrize("value, valid", [(1.0, True), (0.0001, True), (0, False), (1.5, False)])
def test_response_schema_bounds_weight(value, valid):
    """US-SSA-E05-S03 I1: the response schema enforces (0,1]."""
    weight_schema = copy.deepcopy(SCHEMA["$defs"]["scene"]["properties"]["weight"])
    assert Draft202012Validator(weight_schema).is_valid(value) is valid
