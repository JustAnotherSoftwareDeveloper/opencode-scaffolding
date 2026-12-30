"""Precedence-aware OpenCode V2 skill index and finalization checks."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from lib.skill_metadata import SkillClass

from .errors import (
    CatalogDiscoveryError,
    SkillCollisionError,
    UnresolvedSupportError,
)
from .models import default_precedence_for_scope
from .serializers import serialize_skill

if TYPE_CHECKING:
    from collections.abc import Sequence

    from .models import PrecedenceKey, Skill


class SkillIndex:
    """Deterministic, ID-keyed, precedence-aware collection of skills."""

    def __init__(self) -> None:
        """Initialize empty winner, candidate, warning, and error stores."""
        self._winners: dict[str, tuple[Skill, PrecedenceKey]] = {}
        self._candidates: dict[str, list[tuple[Skill, PrecedenceKey]]] = {}
        self._warnings: list[str] = []
        self._errors: list[CatalogDiscoveryError] = []

    def add(
        self,
        skill: Skill,
        *,
        precedence: PrecedenceKey | None = None,
    ) -> None:
        """Add a skill candidate, keeping the highest-precedence record per ID.

        Args:
            skill: Normalized Skill record to index.
            precedence: Optional explicit precedence key; defaults to the scope rank.
        """
        rank = (
            precedence
            if precedence is not None
            else default_precedence_for_scope(skill.scope)
        )
        self._candidates.setdefault(skill.id, []).append((skill, rank))
        existing = self._winners.get(skill.id)
        if existing is None:
            self._winners[skill.id] = (skill, rank)
            return

        old_skill, old_rank = existing
        if rank > old_rank:
            self._warnings.append(
                f"Shadowing '{skill.id}': {old_skill.source}/{old_skill.path} "
                f"replaced by {skill.source}/{skill.path}"
            )
            self._winners[skill.id] = (skill, rank)
        elif rank < old_rank:
            self._warnings.append(
                f"Shadowing '{skill.id}': {skill.source}/{skill.path} "
                f"hidden by {old_skill.source}/{old_skill.path}"
            )

    def add_error(self, error: str | CatalogDiscoveryError) -> None:
        """Record a discovery error for fail-closed finalization.

        Args:
            error: Structured CatalogDiscoveryError or raw error message string.
        """
        if isinstance(error, CatalogDiscoveryError):
            self._errors.append(error)
        else:
            self._errors.append(CatalogDiscoveryError(error))

    @property
    def errors(self) -> list[str]:
        """Formatted messages for all recorded discovery errors."""
        return [str(err) for err in self._errors]

    @property
    def candidates(self) -> dict[str, list[Skill]]:
        """Discovered skill candidates grouped by skill ID."""
        return {
            skill_id: [skill for skill, _ in items]
            for skill_id, items in self._candidates.items()
        }

    @property
    def warnings(self) -> list[str]:
        """Copy of recorded precedence shadowing warnings."""
        return list(self._warnings)

    def resolve(self) -> list[Skill]:
        """Return winning skill records sorted by exact skill ID.

        Returns:
            List of winning Skill records ordered lexicographically by `id`.
        """
        return sorted(
            (skill for skill, _ in self._winners.values()),
            key=lambda skill: skill.id,
        )

    def filter_by_classes(
        self,
        class_filters: Sequence[str | SkillClass],
    ) -> list[Skill]:
        """Return winning skill records matching the requested SkillClass values.

        Args:
            class_filters: Sequence of SkillClass enum values or canonical class names.

        Returns:
            Filtered list of winning Skill records ordered by `id`.
        """
        allowed = {SkillClass(item) for item in class_filters}
        return [skill for skill in self.resolve() if skill.class_ in allowed]

    def to_json(self, class_filters: Sequence[str | SkillClass] = ()) -> str:
        """Serialize resolved (and optionally filtered) records as compact JSON.

        Args:
            class_filters: Optional SkillClass filter sequence.

        Returns:
            Compact UTF-8 JSON array string encoding serialized skill objects.
        """
        skills = (
            self.filter_by_classes(class_filters) if class_filters else self.resolve()
        )
        return json.dumps(
            [serialize_skill(skill) for skill in skills],
            ensure_ascii=False,
        )

    def finalize(self) -> None:
        """Enforce collision-free winners and valid `supports` target references.

        When a single equal-precedence collision or missing support target is the
        sole failure, raises that specific SkillCollisionError or
        UnresolvedSupportError subclass directly.

        Raises:
            CatalogDiscoveryError: When any recorded or aggregated discovery errors
                exist.
        """
        failures: list[CatalogDiscoveryError] = list(self._errors)

        for skill_id in sorted(self._candidates):
            ranked = sorted(
                self._candidates[skill_id],
                key=lambda item: item[1],
                reverse=True,
            )
            if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
                top_rank = ranked[0][1]
                tied_paths = tuple(
                    skill.path for skill, rank in ranked if rank == top_rank
                )
                failures.append(SkillCollisionError(skill_id, tied_paths))

        winners = {skill.id: skill for skill in self.resolve()}
        for skill in winners.values():
            if skill.selection is not None:
                failures.extend(
                    UnresolvedSupportError(skill.id, target)
                    for target in skill.selection.supports
                    if target not in winners
                )

        if len(failures) == 1:
            raise failures[0]
        if failures:
            raise CatalogDiscoveryError("; ".join(str(err) for err in failures))
