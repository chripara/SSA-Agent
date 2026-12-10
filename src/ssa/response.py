"""
>>> STORY-GUIDE  US-SSA-E02-S01 - JSON input contract
Purpose:       build and serialize the failed response for a rejected request (SRS-A §7.2 envelope, §11.5).
Build:         build_failed(schema_version, job_id, code, message) -> dict; serialize(response) -> str.
Contract:      build_failed -> {"schema_version", "job_id", "status": "failed", "error": {"code", "message"}};
               serialize -> UTF-8 JSON text, sorted keys, compact separators (E06-S02 later formalizes canonical JSON).
Pattern:       plain module functions (architecture.md).
Collaborates:  errors.py; called by cli.py.
Tests:         tests/test_response.py::test_builds_failed_response, tests/test_cli.py.
Assumptions:   A-8.
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E01-S01 - Scene list + prompts
Purpose:       build the succeeded response and validate it against the response schema before it is emitted (NFR-005).
Build:         build_succeeded(request, scenes, total) -> dict.
Contract:      validates against schemas/response.schema.json; raises SsaError(SCHEMA_VALIDATION_FAILED) if invalid.
Pattern:       plain module functions (architecture.md).
Collaborates:  schemas/response.schema.json, determinism.py; called by pipeline.py.
Tests:         tests/test_response.py::test_builds_valid_succeeded_response.
Assumptions:   -
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E05-S01 - Schema fields
Purpose:       complete the shape of every scene field in the response schema.
Build:         refine schemas/response.schema.json (controlnet, lora, keyframes item shapes; required/optional).
Contract:      -
Pattern:       plain module functions (architecture.md).
Collaborates:  schemas/response.schema.json
Tests:         tests/test_response.py::test_contract_against_img_stub
Assumptions:   Q-1, Q-12
<<< STORY-GUIDE
"""


def build_failed(schema_version: str, job_id: str, code: str, message: str) -> dict:
    raise NotImplementedError("US-SSA-E02-S01")


def serialize(response: dict) -> str:
    raise NotImplementedError("US-SSA-E02-S01")


def build_succeeded(request, scenes, total) -> dict:
    raise NotImplementedError("US-SSA-E01-S01")
