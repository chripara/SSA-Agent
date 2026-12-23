"""
Priority weights (US-SSA-E05-S03).

weight = importance of a scene for downstream engines, in (0, 1] (Q-14 default):
  raw = words of the scene's passage x (1 + number of characters + number of actions)
  weight = raw / largest raw of the script, rounded to 4 decimals, at least MIN_WEIGHT.
The most important scene gets 1.0, equal scenes get equal weights, and a script whose scenes all
score 0 gives every scene 1.0. Pure function of the scene fields, so it is deterministic.
"""

MIN_WEIGHT = 0.0001
DECIMALS = 4


def weights(scenes: list[dict]) -> list[float]:
    """Return one weight in (0, 1] per scene, in scene order.

    Takes: scenes (list of dicts with source_text, characters, actions).
    Returns: list[float] of the same length; the largest is 1.0.
    """
    raw = [
        len(scene["source_text"].split()) * (1 + len(scene["characters"]) + len(scene["actions"]))
        for scene in scenes
    ]
    top = max(raw, default=0)
    if top == 0:
        return [1.0] * len(scenes)
    return [max(MIN_WEIGHT, round(score / top, DECIMALS)) for score in raw]
