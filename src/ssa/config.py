"""
>>> STORY-GUIDE  US-SSA-E01-S03 - Local LLM only
Purpose:       read deployment settings from environment variables.
Build:         Settings dataclass; load_settings() -> Settings.
Contract:      SSA_MODEL_PATH, SSA_MODEL_ID; SSA_SEED_SECRET added by E06-S02.
Pattern:       plain module functions (architecture.md).
Collaborates:  llm.py, determinism.py
Tests:         tests/test_config.py
Assumptions:   Q-5, Q-17
<<< STORY-GUIDE
"""


def load_settings():
    raise NotImplementedError("US-SSA-E01-S03")
