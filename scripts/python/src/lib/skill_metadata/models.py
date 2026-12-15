"""Typed models and constants for OpenCode skill selection metadata."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

SkillRole = Literal["owner", "support", "reference"]
SkillClass = Literal[
    "operation", "delegated", "inline", "planning", "documentation"
]
TAG_GROUPS = (
    "actions",
    "inputs",
    "outputs",
    "topics",
    "environments",
    "constraints",
)
OPTIONAL_FIELDS = (
    "version",
    "license",
    "compatibility",
    "metadata",
    "permission",
)


class SkillMetadataError(ValueError):
    """Raised when a skill profile violates the direct-selection contract."""


@dataclass(frozen=True)
class SelectionTags:
    """Selection descriptors grouped by tag family."""

    actions: tuple[str, ...] = ()
    inputs: tuple[str, ...] = ()
    outputs: tuple[str, ...] = ()
    topics: tuple[str, ...] = ()
    environments: tuple[str, ...] = ()
    constraints: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, list[str]]:
        """Return non-empty tag groups as JSON-compatible lists."""
        return {
            group: list(getattr(self, group))
            for group in TAG_GROUPS
            if getattr(self, group)
        }


@dataclass(frozen=True)
class SelectionProfile:
    """A skill's selection role, tags, and optional relationship hints."""

    role: SkillRole
    tags: SelectionTags
    aliases: tuple[str, ...] = ()
    use_when: tuple[str, ...] = ()
    not_for: tuple[str, ...] = ()
    supports: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """Return this profile as JSON-compatible data."""
        result: dict[str, Any] = {
            "role": self.role,
            "tags": self.tags.to_dict(),
        }
        if self.aliases:
            result["aliases"] = list(self.aliases)
        for key, value in (
            ("use_when", self.use_when),
            ("not_for", self.not_for),
            ("supports", self.supports),
        ):
            if value:
                result[key] = list(value)
        return result


@dataclass(frozen=True)
class SkillMetadata:
    """Normalized frontmatter values for one skill."""

    name: str
    description: str
    selection: SelectionProfile
    skill_class: SkillClass
    optional: Mapping[str, Any]

    def to_dict(self) -> dict[str, Any]:
        """Return required fields and authored optionals as a dictionary."""
        result = {
            "name": self.name,
            "description": self.description,
            "selection": self.selection.to_dict(),
            "class": self.skill_class,
        }
        result.update(self.optional)
        return result
