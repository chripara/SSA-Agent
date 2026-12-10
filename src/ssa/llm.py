"""
>>> STORY-GUIDE  US-SSA-E01-S03 - Local LLM only
Purpose:       single wrapper around the in-process local model runtime; nothing leaves the machine.
Build:         LocalModel(path, model_id).generate_json(prompt, seed) -> dict; detailed third-party description (comment guide §4).
Contract:      generate_json(prompt: str, seed: int) -> dict; greedy/seeded decoding; errors -> SsaError(SSA_MODEL_INFERENCE_FAILED).
Pattern:       plain module functions (architecture.md).
Collaborates:  config.py; used by segment.py and enrich.py
Tests:         tests/test_network_isolation.py, tests/test_llm.py (fake model)
Assumptions:   A-5, Q-5
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E06-S02 - Determinism
Purpose:       fixed decoding settings and template_version.
Build:         pin temperature 0, seed, template_version constant.
Contract:      -
Pattern:       plain module functions (architecture.md).
Collaborates:  determinism.py
Tests:         tests/test_determinism.py
Assumptions:   Q-16
<<< STORY-GUIDE
"""


class LocalModel:
    """Local model wrapper. Stub: built by US-SSA-E01-S03."""
