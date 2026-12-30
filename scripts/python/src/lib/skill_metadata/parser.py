"""Unified validation and normalization converting YAML frontmatter to SkillMetadata."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, cast

from pydantic import ValidationError

from lib.json_schema import SchemaError

from .dto import SkillMetadataDTO
from .errors import SkillMetadataError
from .schema import validate_selection_schema

if TYPE_CHECKING:
    from lib.json_schema import SchemaIssue

    from .models import SkillMetadata


def _require_string_mapping(data: object) -> tuple[Mapping[str, object] | None, str]:
    if not isinstance(data, Mapping):
        return None, "Frontmatter must be a mapping"
    raw_mapping = cast("Mapping[object, object]", data)
    for key in raw_mapping:
        if not isinstance(key, str):
            return None, "Frontmatter keys must be strings"
    return cast("Mapping[str, object]", raw_mapping), ""


def _coerce_input(raw: Mapping[str, object]) -> dict[str, object]:
    """Convert mapping and tuple inputs into plain containers for strict Pydantic.

    Returns:
        Nested dictionary with Mapping values copied to dicts and tuples to lists.
    """
    result: dict[str, object] = {}
    for key, value in raw.items():
        if isinstance(value, Mapping):
            nested = cast("Mapping[str, object]", value)
            result[key] = _coerce_input(nested)
        elif isinstance(value, tuple):
            items = cast("tuple[object, ...]", value)
            result[key] = list(items)
        else:
            result[key] = value
    return result


def _format_schema_issue(issue: SchemaIssue) -> str:
    location = ".".join(issue.path)
    return f"{location}: {issue.message}" if location else issue.message


def _format_pydantic_errors(exc: ValidationError) -> tuple[str, ...]:
    messages: list[str] = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err["loc"])
        msg = err["msg"]
        # Strip Pydantic's "Value error, " prefix for crisp CLI diagnostics.
        if msg.startswith("Value error, "):
            msg = msg.removeprefix("Value error, ")
        messages.append(f"{loc}: {msg}" if loc else msg)
    return tuple(messages)


def _run_validation_pipeline(
    data: object,
) -> tuple[SkillMetadata | None, tuple[str, ...]]:
    str_mapping, key_error = _require_string_mapping(data)
    if str_mapping is None:
        return None, (key_error,)

    try:
        schema_issues = validate_selection_schema(str_mapping)
    except SchemaError as exc:
        return None, (str(exc),)
    if schema_issues:
        return None, tuple(_format_schema_issue(issue) for issue in schema_issues)

    try:
        dto = SkillMetadataDTO.model_validate(_coerce_input(str_mapping))
    except ValidationError as exc:
        return None, _format_pydantic_errors(exc)
    return dto.to_domain(), ()


def collect_dto_errors(data: object) -> tuple[str, ...]:
    """Validate raw frontmatter solely against the Pydantic SkillMetadataDTO.

    Exposed for schema-vs-DTO parity contract checks; production validation routes
    through `collect_metadata_errors` and `validate_frontmatter`.

    Args:
        data: Unvalidated object decoded from YAML frontmatter.

    Returns:
        Tuple of DTO error messages; empty when SkillMetadataDTO accepts the input.
    """
    str_mapping, key_error = _require_string_mapping(data)
    if str_mapping is None:
        return (key_error,)
    try:
        SkillMetadataDTO.model_validate(_coerce_input(str_mapping))
    except ValidationError as exc:
        return _format_pydantic_errors(exc)
    return ()


def collect_metadata_errors(data: object) -> tuple[str, ...]:
    """Validate frontmatter against the unified JSON Schema and DTO pipeline.

    Runs Draft-2020-12 `skill-selection.schema.json` validation first, then applies
    `SkillMetadataDTO` semantic constraints (such as rejecting self-references in
    `selection.supports` and trailing newlines).

    Args:
        data: Unvalidated object decoded from YAML frontmatter.

    Returns:
        Tuple of deterministic error messages; empty when valid.
    """
    _, errors = _run_validation_pipeline(data)
    return errors


def normalize_skill_metadata(data: object) -> SkillMetadata:
    """Validate and normalize parsed YAML frontmatter into a SkillMetadata entity.

    Args:
        data: Unvalidated mapping decoded from `SKILL.md` frontmatter.

    Returns:
        Immutable SkillMetadata domain model.

    Raises:
        SkillMetadataError: If data is not a mapping or violates any schema or
            semantic constraint.
    """
    meta, errors = _run_validation_pipeline(data)
    if meta is None:
        raise SkillMetadataError("; ".join(errors))
    return meta
