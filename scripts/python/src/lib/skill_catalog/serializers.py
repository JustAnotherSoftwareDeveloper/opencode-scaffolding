"""Wire serialization helpers for normalized skill catalog records."""

from __future__ import annotations

from typing import TYPE_CHECKING

from lib.skill_metadata import serialize_selection_profile

if TYPE_CHECKING:
    from .models import Skill


def serialize_skill(skill: Skill) -> dict[str, object]:
    """Serialize a Skill record into its canonical `collect-skills` wire dictionary.

    Args:
        skill: Immutable Skill catalog record to serialize.

    Returns:
        JSON-serializable dictionary containing core keys and any non-empty
        optional metadata fields.
    """
    result: dict[str, object] = {
        "id": skill.id,
        "name": skill.name,
        "description": skill.description,
        "selection": (
            serialize_selection_profile(skill.selection)
            if skill.selection is not None
            else {}
        ),
        "class": skill.class_.value if skill.class_ is not None else "",
        "path": skill.path,
        "source": skill.source,
    }
    if not skill.autoinvoke:
        result["autoinvoke"] = False
    if skill.version:
        result["version"] = skill.version
    if skill.license:
        result["license"] = skill.license
    if skill.compatibility:
        result["compatibility"] = skill.compatibility
    if skill.permission:
        result["permission"] = skill.permission
    if skill.metadata:
        result["metadata"] = dict(skill.metadata)
    return result
