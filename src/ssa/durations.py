"""
Per-scene durations and the proposed total (US-SSA-E05-S02, SRS-A §8.4, newer SRS FR-SSA-008).

Rule (constants are the Q-13 defaults):
  1. Proposed total = total words / WORDS_PER_SECOND, but at least D_MIN_S per scene.
  2. Each scene's share is proportional to its words. A scene whose share is below D_MIN_S gets
     D_MIN_S; the remaining time is shared again among the other scenes by words, repeated until
     no share is below the floor.
  3. Everything is computed in integer milliseconds; leftover milliseconds go to the largest
     remainders (ties to the earlier scene), so the durations sum exactly to the total.
Failures: no scenes or a negative word count -> DURATION_RECONCILE_FAILED.
"""

from ssa import errors
from ssa.errors import SsaError

WORDS_PER_SECOND = 2.5
D_MIN_S = 2.0
_D_MIN_MS = int(D_MIN_S * 1000)


def durations(scene_word_counts: list[int]) -> tuple[list[float], float]:
    """Return (per-scene durations in seconds, proposed total in seconds).

    Takes: scene_word_counts (list of int >= 0, one per scene, in order).
    Returns: list of float (each >= D_MIN_S, millisecond precision) and their exact sum.
    Fails with: SsaError DURATION_RECONCILE_FAILED.
    """
    count = len(scene_word_counts)
    if count == 0 or any(words < 0 for words in scene_word_counts):
        raise SsaError(
            errors.DURATION_RECONCILE_FAILED, "durations need one non-negative word count per scene"
        )
    total_ms = max(count * _D_MIN_MS, round(sum(scene_word_counts) * 1000 / WORDS_PER_SECOND))
    floored: set[int] = set()
    while True:
        free = [i for i in range(count) if i not in floored]
        budget = total_ms - len(floored) * _D_MIN_MS
        words = sum(scene_word_counts[i] for i in free)
        shares = {
            i: (budget * scene_word_counts[i] / words if words else budget / len(free))
            for i in free
        }
        low = {i for i, share in shares.items() if share < _D_MIN_MS}
        if not low:
            break
        floored |= low
    result = [_D_MIN_MS] * count
    for i, share in shares.items():
        result[i] = int(share)
    leftover = total_ms - sum(result)
    order = sorted(shares, key=lambda i: (-(shares[i] - int(shares[i])), i))
    for i in order[:leftover]:
        result[i] += 1
    return [ms / 1000 for ms in result], total_ms / 1000
