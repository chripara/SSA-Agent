"""
>>> STORY-GUIDE  US-SSA-E02-S01 - JSON input contract
Purpose:       command-line entry point: read one request file and print one response JSON (SRS-A §11.1 CLI binding).
Build:         main(argv) -> int with the command `ssa analyze <request.json>`: load_request; on SsaError print the failed
               response and return 2; on success pass the Request to pipeline.analyze (a stub until US-SSA-E01-S01).
Contract:      stdout: exactly one JSON document (response.build_failed for errors). Exit codes: 0 ok, 2 rejected request, 1 failed job.
Pattern:       thin entry: parse args, call request.load_request, call response; no rules here.
Collaborates:  request.py, response.py, errors.py.
Tests:         tests/test_cli.py.
Assumptions:   A-2 (sync CLI), A-8 (echo schema_version and job_id when readable).
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E01-S01 - Scene list + prompts
Purpose:       run the pipeline on the validated request and print the succeeded response.
Build:         call pipeline.analyze(request) and response.serialize.
Collaborates:  pipeline.py, response.py.
Tests:         tests/test_cli.py::test_prints_succeeded_response.
<<< STORY-GUIDE

>>> STORY-GUIDE  US-SSA-E06-S03 - JSON-only I/O
Purpose:       guarantee stdout carries only the response JSON; logs go to stderr.
Tests:         tests/test_cli.py::test_stdout_is_only_json.
<<< STORY-GUIDE
"""


def main(argv: list[str] | None = None) -> int:
    raise NotImplementedError("US-SSA-E02-S01")
