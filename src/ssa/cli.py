"""
Command-line entry point: `ssa analyze <request.json>` (SRS-A §11.1 CLI binding, US-SSA-E02-S01).

Reads one request file and prints exactly one response JSON line on stdout. Exit codes: 0
succeeded, 2 request rejected (SsaError from request loading), 1 analysis failed. Any unexpected
exception during analysis is reported as INTERNAL_ERROR instead of a traceback, so stdout always
holds one JSON document. Until US-SSA-E01-S01 the analysis is a stub, so a valid request ends with
INTERNAL_ERROR.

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

import argparse
import json
import logging
import sys
from pathlib import Path

from ssa import errors, pipeline
from ssa.errors import SsaError
from ssa.request import load_request
from ssa.response import build_failed, serialize

logger = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    """Run the command line and return the exit code.

    Does: parses argv, loads the request, runs the analysis and prints one JSON line on stdout.
    Takes: argv (list of str, without the program name; None reads sys.argv).
    Returns: 0 succeeded, 2 rejected request, 1 failed analysis.
    """
    parser = argparse.ArgumentParser(prog="ssa", description="Semantic Scene Analyzer")
    commands = parser.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser(
        "analyze", help="analyze one request file and print the response JSON"
    )
    analyze.add_argument("request_file")
    args = parser.parse_args(argv)

    try:
        request = load_request(args.request_file)
    except SsaError as error:
        _print(build_failed(_readable_job_id(args.request_file), error.code, error.message))
        return 2
    try:
        response = pipeline.analyze(request)
    except SsaError as error:
        _print(build_failed(request.job_id, error.code, error.message))
        return 1
    except Exception as exc:  # noqa: BLE001 - stdout must stay one JSON document
        logger.exception("analysis failed unexpectedly")
        _print(
            build_failed(
                request.job_id, errors.INTERNAL_ERROR, f"internal error: {type(exc).__name__}"
            )
        )
        return 1
    _print(response)
    return 0


def _print(response: dict) -> None:
    sys.stdout.write(serialize(response) + "\n")


def _readable_job_id(path: str) -> str:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return ""
    job_id = data.get("job_id") if isinstance(data, dict) else None
    return job_id if isinstance(job_id, str) else ""
