"""Tests for durations (US-SSA-E05-S02, SRS-A §8.4)."""

import pytest

from ssa import errors
from ssa.durations import D_MIN_S, WORDS_PER_SECOND, durations
from ssa.errors import SsaError


def test_durations_sum_to_total():
    """US-SSA-E05-S02 C1, I2: the sum equals the proposed total within 1e-6."""
    per_scene, total = durations([17, 4, 120, 33, 9])
    assert abs(sum(per_scene) - total) <= 1e-6
    assert total == pytest.approx(183 / WORDS_PER_SECOND, abs=1e-3)


def test_each_duration_is_positive_and_at_least_the_floor():
    """I1."""
    per_scene, _ = durations([1, 0, 500])
    assert all(d >= D_MIN_S for d in per_scene)


def test_durations_are_proportional_to_words():
    """I3: without floors, a scene with twice the words gets twice the time."""
    per_scene, total = durations([50, 100, 150])
    assert per_scene == [20.0, 40.0, 60.0]
    assert total == 120.0


def test_floor_takes_time_from_the_other_scenes():
    per_scene, total = durations([1, 99])
    assert total == 40.0
    assert per_scene[0] == D_MIN_S
    assert per_scene[1] == 38.0


def test_short_script_total_is_raised_to_the_floors():
    per_scene, total = durations([1, 1, 1])
    assert per_scene == [D_MIN_S] * 3 and total == 3 * D_MIN_S


def test_millisecond_precision_and_determinism():
    first = durations([7, 11, 13])
    assert first == durations([7, 11, 13])
    assert all(round(d * 1000) == d * 1000 for d in first[0])


@pytest.mark.parametrize("counts", [[], [-1, 5]])
def test_impossible_split_is_reported(counts):
    """I4."""
    with pytest.raises(SsaError) as info:
        durations(counts)
    assert info.value.code == errors.DURATION_RECONCILE_FAILED
