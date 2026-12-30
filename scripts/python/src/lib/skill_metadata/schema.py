"""Packaged Draft-2020-12 schema loader and validator for skill selection profiles."""

from __future__ import annotations

import json
from importlib import resources
from typing import TYPE_CHECKING, cast

from lib.json_schema import SchemaError, load_schema, validate_draft202012

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path

    from lib.json_schema import SchemaIssue

SCHEMA_FILENAME = "skill-selection.schema.json"


def _read_packaged_schema_text() -> str:
    return (
        resources.files("lib.skill_metadata")
        .joinpath(SCHEMA_FILENAME)
        .read_text(encoding="utf-8")
    )


def load_skill_metadata_schema(
    *,
    path: Path | None = None,
    resource_loader: Callable[[], str] | None = None,
) -> dict[str, object]:
    """Load the canonical Draft-2020-12 skill selection JSON Schema.

    Uses `importlib.resources` for the bundled schema when `path` and
    `resource_loader` are omitted so loading works reliably from both editable
    checkouts and installed wheels.

    Args:
        path: Optional explicit filesystem path overriding the packaged schema.
        resource_loader: Optional zero-argument callable returning raw UTF-8 JSON
            schema text, used to inject alternate or failing packaged resources.

    Returns:
        Parsed JSON Schema dictionary.

    Raises:
        SchemaError: If the schema file cannot be read or is not a valid JSON object.
    """
    if path is not None:
        return load_schema(path)
    loader = (
        resource_loader if resource_loader is not None else _read_packaged_schema_text
    )
    try:
        raw_text = loader()
    except OSError as exc:
        raise SchemaError(f"Failed to read packaged {SCHEMA_FILENAME}: {exc}") from exc
    try:
        loaded: object = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise SchemaError(f"Invalid JSON in packaged {SCHEMA_FILENAME}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise SchemaError(f"Packaged {SCHEMA_FILENAME} must be a JSON object")
    return cast("dict[str, object]", loaded)


def validate_selection_schema(
    data: Mapping[str, object],
    *,
    schema: Mapping[str, object] | None = None,
) -> tuple[SchemaIssue, ...]:
    """Validate raw frontmatter data against the canonical Draft-2020-12 schema.

    Args:
        data: Parsed YAML frontmatter mapping to validate.
        schema: Optional preloaded schema mapping; defaults to the packaged schema.

    Returns:
        Deterministically sorted tuple of SchemaIssue instances (empty when valid).

    Raises:
        SchemaError: If the schema cannot be loaded or is invalid.
    """
    effective_schema = schema if schema is not None else load_skill_metadata_schema()
    return validate_draft202012(data, effective_schema)
