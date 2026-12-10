"""
Command-line entry point: `ssa analyze <request.json>` (SRS-A §11.1 CLI binding, US-SSA-E02-S01).

Reads one request file and prints exactly one response JSON line on stdout. Exit codes: 0
succeeded, 2 request rejected (SsaError from request loading), 1 analysis failed. Any unexpected
exception during analysis is reported as INTERNAL_ERROR instead of a traceback, so stdout always
holds one JSON document. A valid request runs the analysis (ssa.pipeline, US-SSA-E01-S01), which
needs the local model settings (SSA_MODEL_ID) and prints the succeeded response.

JSON-only I/O (US-SSA-E06-S03): the request file is the only functional input and the response
line on stdout the only functional output. Logs go to stderr (INFO and above, configured here
when no handler exists); anything printed during loading or analysis is redirected to stderr;
argument errors also answer with a failed response (INVALID_INPUT, exit 2). `--help` is the one
non-JSON output, because it is not an analysis call. Logs never feed the result.
"""

import argparse
import contextlib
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

    Does: parses argv, loads the request, runs the analysis and prints one JSON line on stdout;
    logs and any other printed text go to stderr (US-SSA-E06-S03).
    Takes: argv (list of str, without the program name; None reads sys.argv).
    Returns: 0 succeeded, 2 rejected request or invalid arguments, 1 failed analysis.
    """
    logging.basicConfig(
        stream=sys.stderr, level=logging.INFO, format="%(levelname)s %(name)s %(message)s"
    )
    try:
        args = _parser().parse_args(argv)
    except _ArgumentError as error:
        _print(sys.stdout, build_failed("", errors.INVALID_INPUT, f"/: {error}"))
        return 2
    out = sys.stdout
    with contextlib.redirect_stdout(sys.stderr):
        return _run(args.request_file, out)


def _run(request_file: str, out) -> int:
    try:
        request = load_request(request_file)
    except SsaError as error:
        _print(out, build_failed(_readable_job_id(request_file), error.code, error.message))
        return 2
    try:
        response = pipeline.analyze(request)
    except SsaError as error:
        _print(out, build_failed(request.job_id, error.code, error.message))
        return 1
    except Exception as exc:  # noqa: BLE001 - stdout must stay one JSON document
        logger.exception("analysis failed unexpectedly")
        _print(
            out,
            build_failed(
                request.job_id, errors.INTERNAL_ERROR, f"internal error: {type(exc).__name__}"
            ),
        )
        return 1
    _print(out, response)
    return 0


class _ArgumentError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str):  # argparse would print usage and exit
        raise _ArgumentError(f"invalid arguments: {message}; usage: ssa analyze <request.json>")


def _parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="ssa", description="Semantic Scene Analyzer")
    commands = parser.add_subparsers(dest="command", required=True, parser_class=_Parser)
    analyze = commands.add_parser(
        "analyze", help="analyze one request file and print the response JSON"
    )
    analyze.add_argument("request_file")
    return parser


def _print(out, response: dict) -> None:
    out.write(serialize(response) + "\n")


def _readable_job_id(path: str) -> str:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return ""
    job_id = data.get("job_id") if isinstance(data, dict) else None
    return job_id if isinstance(job_id, str) else ""
