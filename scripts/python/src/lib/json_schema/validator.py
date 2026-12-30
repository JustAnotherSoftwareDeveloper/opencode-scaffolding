"""JSON Schema file loading and cached Draft-07 and Draft-2020-12 validation."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from functools import lru_cache
from typing import TYPE_CHECKING, Protocol, assert_never, cast

from jsonschema import Draft7Validator, Draft202012Validator
from jsonschema.exceptions import SchemaError as JsonSchemaSpecError

from .errors import SchemaError
from .models import SchemaDraft, SchemaIssue

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from pathlib import Path

    from jsonschema.exceptions import ValidationError as JsonSchemaValidationError


class _ValidatorLike(Protocol):
    """Minimal validator protocol satisfied by jsonschema validator classes."""

    def iter_errors(self, instance: object) -> Iterator[JsonSchemaValidationError]: ...


def _canonical_schema_key(schema: Mapping[str, object]) -> tuple[str, str]:
    try:
        raw = json.dumps(
            schema,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise SchemaError(f"Schema is not JSON-serializable: {exc}") from exc
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return digest, raw


@lru_cache(maxsize=32)
def _compile_validator(
    draft: SchemaDraft,
    _digest: str,
    schema_json: str,
) -> Draft7Validator | Draft202012Validator:
    schema_obj = cast("Mapping[str, object]", json.loads(schema_json))
    match draft:
        case SchemaDraft.DRAFT7:
            Draft7Validator.check_schema(schema_obj)
            return Draft7Validator(schema_obj)
        case SchemaDraft.DRAFT202012:
            Draft202012Validator.check_schema(schema_obj)
            return Draft202012Validator(schema_obj)
        case _:
            assert_never(draft)


def _normalize_instance(value: object) -> object:
    if isinstance(value, Mapping):
        mapping = cast("Mapping[object, object]", value)
        normalized: dict[str, object] = {}
        for key, item in mapping.items():
            if not isinstance(key, str):
                raise SchemaError(
                    f"Instance mapping keys must be strings, got {type(key).__name__}"
                )
            normalized[key] = _normalize_instance(item)
        return normalized
    if isinstance(value, list | tuple):
        items = cast("Sequence[object]", value)
        return [_normalize_instance(item) for item in items]
    return value


def load_schema(path: Path) -> dict[str, object]:
    """Load and validate a JSON Schema object from disk.

    Args:
        path: Path to a UTF-8 JSON Schema document.

    Returns:
        Parsed top-level JSON Schema dictionary.

    Raises:
        SchemaError: If the file is unreadable, invalid JSON, or not a JSON object.
    """
    try:
        raw_text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise SchemaError(f"Failed to read schema {path}: {exc}", path=path) from exc
    try:
        loaded: object = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise SchemaError(f"Invalid JSON in schema {path}: {exc}", path=path) from exc
    if not isinstance(loaded, dict):
        raise SchemaError(f"Schema {path} must be a JSON object", path=path)
    return cast("dict[str, object]", loaded)


def validate_schema(
    instance: object,
    schema: Mapping[str, object],
    *,
    draft: SchemaDraft,
) -> tuple[SchemaIssue, ...]:
    """Validate an instance against a JSON Schema under the requested draft.

    Args:
        instance: JSON-compatible Python data structure to validate.
        schema: Parsed JSON Schema mapping.
        draft: JSON Schema specification draft to enforce.

    Returns:
        Deterministically sorted tuple of validation issues (empty when valid).

    Raises:
        SchemaError: If the supplied schema is not JSON-serializable or is invalid
            under the requested draft, or if an instance mapping uses a non-string key.
    """
    digest, schema_json = _canonical_schema_key(schema)
    try:
        validator = _compile_validator(draft, digest, schema_json)
    except JsonSchemaSpecError as exc:
        raise SchemaError(f"Invalid {draft} schema: {exc.message}") from exc

    normalized = _normalize_instance(instance)
    typed_validator = cast("_ValidatorLike", validator)
    issues = [
        SchemaIssue(
            path=tuple(str(part) for part in err.absolute_path),
            message=err.message,
        )
        for err in typed_validator.iter_errors(normalized)
    ]
    issues.sort(key=lambda issue: (issue.path, issue.message))
    return tuple(issues)


def validate_draft7(
    instance: object,
    schema: Mapping[str, object],
) -> tuple[SchemaIssue, ...]:
    """Validate an instance against a JSON Schema Draft-07 specification.

    Args:
        instance: JSON-compatible Python value to validate.
        schema: Parsed Draft-07 schema mapping.

    Returns:
        Deterministically sorted tuple of validation issues (empty when valid).

    Raises:
        SchemaError: If the schema is not a valid Draft-07 specification.
    """
    return validate_schema(instance, schema, draft=SchemaDraft.DRAFT7)


def validate_draft202012(
    instance: object,
    schema: Mapping[str, object],
) -> tuple[SchemaIssue, ...]:
    """Validate an instance against a JSON Schema Draft-2020-12 specification.

    Args:
        instance: JSON-compatible Python value to validate.
        schema: Parsed Draft-2020-12 schema mapping.

    Returns:
        Deterministically sorted tuple of validation issues (empty when valid).

    Raises:
        SchemaError: If the schema is not a valid Draft-2020-12 specification.
    """
    return validate_schema(instance, schema, draft=SchemaDraft.DRAFT202012)


def format_issues(issues: Sequence[SchemaIssue]) -> tuple[str, ...]:
    """Format validation issues into canonical `path: message` diagnostic strings.

    Args:
        issues: Sequence of structured schema validation issues.

    Returns:
        Tuple of formatted diagnostic lines preserving input order.
    """
    return tuple(issue.formatted for issue in issues)
