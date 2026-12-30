"""Boundary normalization converting raw YAML frontmatter into SkillMetadata."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, cast

from pydantic import ValidationError

from .dto import SkillMetadataDTO
from .errors import SkillMetadataError

if TYPE_CHECKING:
    from .models import SkillMetadata


def _coerce_enum_strings(raw: Mapping[str, object]) -> dict[str, object]:
    """Convert mapping inputs into plain dicts for strict Pydantic validation."""
    result: dict[str, object] = {}
    for key, value in raw.items():
        if isinstance(value, Mapping):
            nested = cast("Mapping[str, object]", value)
            result[key] = _coerce_enum_strings(nested)
        elif isinstance(value, tuple):
            items = cast("tuple[object, ...]", value)
            result[key] = list(items)
        else:
            result[key] = value
    return result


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


def collect_metadata_errors(data: object) -> tuple[str, ...]:
    """Validate raw frontmatter data and return all contract error messages.

    Args:
        data: Unvalidated object decoded from YAML frontmatter.

    Returns:
        Tuple of error messages; empty when the frontmatter satisfies the contract.
    """
    if not isinstance(data, Mapping):
        return ("Frontmatter must be a mapping",)
    raw_mapping = cast("Mapping[object, object]", data)
    for key in raw_mapping:
        if not isinstance(key, str):
            return ("Frontmatter keys must be strings",)
    str_mapping = cast("Mapping[str, object]", raw_mapping)
    try:
        SkillMetadataDTO.model_validate(_coerce_enum_strings(str_mapping))
    except ValidationError as exc:
        return _format_pydantic_errors(exc)
    return ()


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
    if not isinstance(data, Mapping):
        raise SkillMetadataError("Frontmatter must be a mapping")
    raw_mapping = cast("Mapping[object, object]", data)
    for key in raw_mapping:
        if not isinstance(key, str):
            raise SkillMetadataError("Frontmatter keys must be strings")
    str_mapping = cast("Mapping[str, object]", raw_mapping)
    try:
        dto = SkillMetadataDTO.model_validate(_coerce_enum_strings(str_mapping))
    except ValidationError as exc:
        messages = _format_pydantic_errors(exc)
        raise SkillMetadataError("; ".join(messages)) from exc
    return dto.to_domain()
