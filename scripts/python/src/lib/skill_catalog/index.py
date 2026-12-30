"""Precedence-aware OpenCode V2 skill index and finalization checks."""

from __future__ import annotations

import json
from collections.abc import Sequence

from .errors import (
    CatalogDiscoveryError,
    SkillCollisionError,
    UnresolvedSupportError,
)
from .models import PrecedenceKey, Skill, default_precedence_for_scope
from .skill_class import SkillClass


class SkillIndex:
    """Deterministic, ID-keyed, precedence-aware collection of skills."""

    def __init__(self) -> None:
        """Initialize empty winner, candidate, warning, and error stores."""
        self._winners: dict[str, tuple[Skill, PrecedenceKey]] = {}
        self._candidates: dict[str, list[tuple[Skill, PrecedenceKey]]] = {}
        self._warnings: list[str] = []
        self._errors: list[CatalogDiscoveryError] = []

    def add(
        self, skill: Skill, *, precedence: PrecedenceKey | None = None
    ) -> None:
        """Add *skill*, keeping the highest-precedence record per ID."""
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
        """Record a discovery error for fail-closed finalization."""
        if isinstance(error, CatalogDiscoveryError):
            self._errors.append(error)
        else:
            self._errors.append(CatalogDiscoveryError(error))

    @property
    def errors(self) -> list[str]:
        """Return formatted messages for all recorded discovery errors."""
        return [str(err) for err in self._errors]

    @property
    def candidates(self) -> dict[str, list[Skill]]:
        """Return discovered candidates grouped by skill ID."""
        return {
            skill_id: [skill for skill, _ in items]
            for skill_id, items in self._candidates.items()
        }

    @property
    def warnings(self) -> list[str]:
        """Return a copy of recorded precedence shadowing warnings."""
        return list(self._warnings)

    def resolve(self) -> list[Skill]:
        """Return winning skill records sorted by exact skill ID."""
        return sorted(
            (skill for skill, _ in self._winners.values()),
            key=lambda skill: skill.id,
        )

    def filter_by_classes(
        self, class_filters: Sequence[str | SkillClass]
    ) -> list[Skill]:
        """Return winning records matching *class_filters*."""
        allowed = {SkillClass(item) for item in class_filters}
        return [skill for skill in self.resolve() if skill.class_ in allowed]

    def to_json(self, class_filters: Sequence[str | SkillClass] = ()) -> str:
        """Serialize resolved (and optionally filtered) records as JSON."""
        skills = (
            self.filter_by_classes(class_filters)
            if class_filters
            else self.resolve()
        )
        return json.dumps([skill.to_dict() for skill in skills])

    def finalize(self) -> None:
        """Enforce collision-free winners and valid ``supports`` targets."""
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
            if skill.selection:
                for target in skill.selection.supports:
                    if target not in winners:
                        failures.append(
                            UnresolvedSupportError(skill.id, target)
                        )

        if len(failures) == 1:
            raise failures[0]
        if failures:
            raise CatalogDiscoveryError("; ".join(str(err) for err in failures))
