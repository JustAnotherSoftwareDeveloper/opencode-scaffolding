"""Normalized skill catalog record and precedence-aware index."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from lib.skill_metadata import SelectionProfile

SOURCE_PRIORITY: dict[str, int] = {
    "project": 5,
    "extra": 4,
    "global": 3,
    "archive": 2,
}
_LOCATION_PRIORITY = {
    ".opencode/skills/": 3,
    ".claude/skills/": 2,
    ".agents/skills/": 1,
}


@dataclass
class Skill:
    """One normalized skill catalog entry."""

    name: str
    description: str = ""
    selection: SelectionProfile | None = None
    class_: str = ""
    path: str = ""
    source: str = ""
    version: str = ""
    license: str = ""
    compatibility: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    permission: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Project required keys plus authored optional metadata."""
        result: dict[str, Any] = {
            "name": self.name,
            "description": self.description,
            "selection": self.selection.to_dict() if self.selection else {},
            "class": self.class_,
            "path": self.path,
            "source": self.source,
        }
        for key in ("version", "license", "compatibility", "permission"):
            value = getattr(self, key)
            if value:
                result[key] = value
        if self.metadata:
            result["metadata"] = self.metadata
        return result


class SkillIndex:
    """Deterministic, precedence-aware collection of skill records."""

    def __init__(self) -> None:
        """Initialize empty skill, candidate, error, and warning stores."""
        self._skills: dict[str, Skill] = {}
        self._warnings: list[str] = []
        self._discovery_errors: list[str] = []
        self._discovery_candidates: dict[str, list[Skill]] = {}

    @staticmethod
    def source_priority(source: str, location: str = "") -> tuple[int, int]:
        """Return ``(source_rank, location_rank)`` precedence tuple."""
        source_rank = SOURCE_PRIORITY.get(source, 0)
        location_rank = max(
            (
                rank
                for marker, rank in _LOCATION_PRIORITY.items()
                if marker in location
            ),
            default=0,
        )
        return source_rank, location_rank

    def add(self, skill: Skill) -> None:
        """Add *skill*, keeping the higher-precedence record on collisions."""
        self._discovery_candidates.setdefault(skill.name, []).append(skill)
        existing = self._skills.get(skill.name)
        if existing is None:
            self._skills[skill.name] = skill
            return
        new_rank = self.source_priority(skill.source, skill.path)
        old_rank = self.source_priority(existing.source, existing.path)
        if new_rank > old_rank:
            self._warnings.append(
                f"Shadowing '{skill.name}': {existing.source}/{existing.path} "
                f"replaced by {skill.source}/{skill.path}"
            )
            self._skills[skill.name] = skill
        elif new_rank < old_rank:
            self._warnings.append(
                f"Shadowing '{skill.name}': {skill.source}/{skill.path} "
                f"hidden by {existing.source}/{existing.path}"
            )

    def add_error(self, message: str) -> None:
        """Record a discovery error."""
        self._discovery_errors.append(message)

    @property
    def errors(self) -> list[str]:
        """Return a copy of recorded discovery errors."""
        return list(self._discovery_errors)

    @property
    def candidates(self) -> dict[str, list[Skill]]:
        """Return discovered candidates grouped by skill name."""
        return {
            name: list(items)
            for name, items in self._discovery_candidates.items()
        }

    def resolve(self) -> list[Skill]:
        """Return winning skill records sorted by name."""
        return sorted(self._skills.values(), key=lambda skill: skill.name)

    def filter_by_classes(self, class_filters: tuple[str, ...]) -> list[Skill]:
        """Return winning records matching *class_filters*."""
        allowed = set(class_filters)
        return [skill for skill in self.resolve() if skill.class_ in allowed]

    def to_json(self, class_filters: tuple[str, ...] = ()) -> str:
        """Serialize resolved (and optionally filtered) records as JSON."""
        skills = (
            self.filter_by_classes(class_filters)
            if class_filters
            else self.resolve()
        )
        return json.dumps([skill.to_dict() for skill in skills])

    @property
    def warnings(self) -> list[str]:
        """Return a copy of precedence warnings."""
        return list(self._warnings)
