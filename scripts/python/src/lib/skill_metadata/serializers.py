"""Wire serializers converting skill metadata domain objects to JSON-ready dicts."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import SelectionProfile, SkillMetadata, SkillValidationResult


def serialize_selection_profile(profile: SelectionProfile) -> dict[str, object]:
    """Serialize a SelectionProfile domain model to its canonical wire dict.

    Args:
        profile: Immutable selection profile value object.

    Returns:
        JSON-serializable dictionary omitting empty optional lists.
    """
    payload: dict[str, object] = {
        "role": str(profile.role),
        "tags": {
            group: list(values) for group, values in profile.tags.non_empty_groups
        },
    }
    if profile.aliases:
        payload["aliases"] = list(profile.aliases)
    if profile.use_when:
        payload["use_when"] = list(profile.use_when)
    if profile.not_for:
        payload["not_for"] = list(profile.not_for)
    if profile.supports:
        payload["supports"] = list(profile.supports)
    return payload


def serialize_skill_metadata(meta: SkillMetadata) -> dict[str, object]:
    """Serialize a SkillMetadata domain entity to its canonical wire dictionary.

    Args:
        meta: Immutable skill metadata entity.

    Returns:
        JSON-serializable dictionary matching the `SKILL.md` frontmatter contract.
    """
    payload: dict[str, object] = {
        "name": meta.name,
        "description": meta.description,
        "selection": serialize_selection_profile(meta.selection),
        "class": str(meta.skill_class),
    }
    if meta.version is not None:
        payload["version"] = meta.version
    if meta.license is not None:
        payload["license"] = meta.license
    if meta.compatibility is not None:
        payload["compatibility"] = meta.compatibility
    if meta.permission is not None:
        payload["permission"] = meta.permission
    if meta.metadata:
        payload["metadata"] = dict(meta.metadata)
    return payload


def serialize_validation_result(result: SkillValidationResult) -> dict[str, object]:
    """Serialize a SkillValidationResult to the frozen CLI JSON envelope.

    Args:
        result: File validation result containing error diagnostics.

    Returns:
        Dictionary with `valid` boolean and `errors` list of strings.
    """
    return {
        "valid": result.valid,
        "errors": list(result.errors),
    }
