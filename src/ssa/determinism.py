"""
>>> STORY-GUIDE  US-SSA-E06-S02 - Determinism
Purpose:       seed derivation and canonical JSON (SRS-A §9.1, §9.6).
Build:         master_seed(request, secret) -> int; scene_seed(master, job_id, order, scene_id) -> int; canonical_json(obj) -> str.
Contract:      HMAC-SHA256(secret, job_id) truncated to 64 bits when no seed; canonical: sorted keys, separators (',', ':'), ensure_ascii False; SSA_DETERMINISM_CONFIG_INVALID.
Pattern:       plain module functions (architecture.md).
Collaborates:  config.py, response.py
Tests:         tests/test_determinism.py
Assumptions:   Q-16, Q-17
<<< STORY-GUIDE
"""


def canonical_json(obj) -> str:
    raise NotImplementedError("US-SSA-E06-S02")
