"""
Load, validate and normalize an analysis request (US-SSA-E02-S01).

The JSON Schema file schemas/request.schema.json (SRS-A §7.1, §7.3) is the single source of field
rules; this module only parses the JSON, runs the schema, maps the result to one error code
(docs/error-codes.md) and builds a typed Request with normalized text.

How it works:
  1. Decode the bytes as UTF-8 (a leading BOM is accepted) and parse JSON -> INVALID_JSON on failure.
  2. Collect every schema violation, plus EMPTY_SCRIPT when the text is a string that is empty after
     Unicode trim (the schema cannot trim).
  3. Map each violation to a code by its field and keyword, then report the one with the highest
     priority (ERROR_PRIORITY), ties broken by JSON Pointer, so the same input always gives the same error.
  4. Normalize the text (text.normalize_text) and reject it with NON_ENGLISH_TEXT when
     language.is_english says it is not English (US-SSA-E01-S02).
  5. Build Request with the normalized text.
"""

import json
from dataclasses import dataclass
from functools import cache
from importlib import resources
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError

from ssa import errors
from ssa.errors import SsaError
from ssa.language import is_english
from ssa.text import normalize_text

ERROR_PRIORITY = (
    errors.MISSING_FIELD,
    errors.UNKNOWN_FIELD,
    errors.INVALID_SCHEMA_VERSION,
    errors.INVALID_REQUEST_TYPE,
    errors.INVALID_JOB_ID,
    errors.EMPTY_SCRIPT,
    errors.UNSUPPORTED_LANGUAGE,
    errors.INVALID_STYLE_TAGS,
    errors.INVALID_INPUT,
)

FIELD_CODES = {
    ("schema_version",): errors.INVALID_SCHEMA_VERSION,
    ("request_type",): errors.INVALID_REQUEST_TYPE,
    ("job_id",): errors.INVALID_JOB_ID,
    ("input", "options", "language"): errors.UNSUPPORTED_LANGUAGE,
}

TEXT_PATH = ("input", "script_document", "text")
STYLE_TAGS_PATH = ("input", "options", "style_tags")


@dataclass(frozen=True)
class Request:
    """A validated analysis request with normalized script text; language defaults to "en"."""

    schema_version: str
    job_id: str
    text: str
    language: str = "en"
    seed: int | None = None
    style_tags: tuple[str, ...] = ()


def load_request(path: Path | str) -> Request:
    """Read a request file and return the validated Request.

    Does: reads the file at path and delegates to parse_request.
    Takes: path (Path or str) of a UTF-8 JSON file.
    Returns: Request.
    Fails with: SsaError INVALID_INPUT when the file cannot be read, INVALID_JSON when it is not
    UTF-8, and every code of parse_request.
    """
    try:
        data = Path(path).read_bytes()
    except OSError as exc:
        raise SsaError(errors.INVALID_INPUT, f"cannot read request file: {exc.strerror}") from exc
    try:
        raw = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise SsaError(errors.INVALID_JSON, f"request file is not UTF-8: {exc.reason}") from exc
    return parse_request(raw)


def parse_request(raw: str) -> Request:
    """Parse and validate request JSON text and return the Request.

    Does: parses raw, validates it against the request schema and normalizes the script text.
    Takes: raw (str), the JSON document.
    Returns: Request with schema_version, job_id, normalized text, language ("en" when omitted)
    seed (None when omitted) and style_tags (empty tuple when omitted).
    Fails with: SsaError with one code (docs/error-codes.md) and the JSON Pointer of the field:
    INVALID_JSON, MISSING_FIELD, UNKNOWN_FIELD, INVALID_SCHEMA_VERSION, INVALID_REQUEST_TYPE,
    INVALID_JOB_ID, EMPTY_SCRIPT, UNSUPPORTED_LANGUAGE, INVALID_STYLE_TAGS, INVALID_INPUT (schema
    checks, by priority),
    then NON_ENGLISH_TEXT when the normalized text is not English (ssa.language).
    """
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SsaError(
            errors.INVALID_JSON,
            f"request is not valid JSON: {exc.msg} at line {exc.lineno} column {exc.colno}",
        ) from exc
    violations = [_violation(error) for error in _validator().iter_errors(data)]
    text = _get(data, TEXT_PATH)
    if isinstance(text, str) and not text.strip():
        violations.append(
            (errors.EMPTY_SCRIPT, _pointer(TEXT_PATH), "text is empty or whitespace only")
        )
    if violations:
        code, pointer, reason = min(violations, key=lambda v: (ERROR_PRIORITY.index(v[0]), v[1]))
        raise SsaError(code, f"{pointer or '/'}: {reason}", pointer)
    normalized = normalize_text(text)
    if not is_english(normalized):
        pointer = _pointer(TEXT_PATH)
        raise SsaError(errors.NON_ENGLISH_TEXT, f"{pointer}: text is not English", pointer)
    options = data["input"].get("options", {})
    seed = options.get("determinism", {}).get("seed")
    return Request(
        schema_version=data["schema_version"],
        job_id=data["job_id"],
        text=normalized,
        language=options.get("language", "en"),
        seed=None if seed is None else int(seed),
        style_tags=tuple(options.get("style_tags", ())),
    )


@cache
def _validator() -> Draft202012Validator:
    schema = json.loads(
        resources.files("ssa").joinpath("schemas/request.schema.json").read_text(encoding="utf-8")
    )
    return Draft202012Validator(schema)


def _violation(error: ValidationError) -> tuple[str, str, str]:
    path = tuple(error.absolute_path)
    if error.validator == "required":
        missing = sorted(set(error.validator_value) - set(error.instance))[0]
        return errors.MISSING_FIELD, _pointer((*path, missing)), "required field is missing"
    if error.validator == "additionalProperties":
        allowed = set(error.schema.get("properties", {}))
        extra = sorted(set(error.instance) - allowed)[0]
        return errors.UNKNOWN_FIELD, _pointer((*path, extra)), "field is not allowed"
    if path == TEXT_PATH and error.validator == "minLength":
        return errors.EMPTY_SCRIPT, _pointer(path), "text is empty or whitespace only"
    if path[: len(STYLE_TAGS_PATH)] == STYLE_TAGS_PATH:
        return errors.INVALID_STYLE_TAGS, _pointer(path), error.message
    return FIELD_CODES.get(path, errors.INVALID_INPUT), _pointer(path), error.message


def _get(data, path: tuple[str, ...]):
    for key in path:
        if not isinstance(data, dict) or key not in data:
            return None
        data = data[key]
    return data


def _pointer(path: tuple) -> str:
    return "".join("/" + str(part).replace("~", "~0").replace("/", "~1") for part in path)
