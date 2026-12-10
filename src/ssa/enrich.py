"""
>>> STORY-GUIDE  US-SSA-E04-S01 - Clarity over density
Purpose:       write a short, clear prompt per scene.
Build:         refine_prompt(scene, model, seed) -> str.
Contract:      10-60 words, subject, setting, action; no repeated descriptor.
Pattern:       plain module functions (architecture.md).
Collaborates:  llm.py
Tests:         tests/test_enrich.py
Assumptions:   Q-10
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E04-S02 - Camera direction
Purpose:       choose shot type and angle with continuity.
Build:         choose_camera(scenes) -> list[str].
Contract:      vocabulary from vocab.py; priority order documented; SSA_CAMERA_CONTINUITY_FAILED.
Pattern:       plain module functions (architecture.md).
Collaborates:  vocab.py
Tests:         tests/test_enrich.py
Assumptions:   Q-1 (string vs array)
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E04-S03 - Style tags per scene
Purpose:       give every scene >= 1 sorted style tag.
Build:         style_tags(scene, user_tags) -> list[str].
Contract:      sorted by code point; user tag rule per Q-11.
Pattern:       plain module functions (architecture.md).
Collaborates:  vocab.py
Tests:         tests/test_enrich.py
Assumptions:   Q-11
<<< STORY-GUIDE
"""


def refine_prompt(scene, model, seed) -> str:
    raise NotImplementedError("US-SSA-E04-S01")
