"""Injectable collaborator protocols for deterministic plan-audit orchestration."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from pathlib import Path

    from .models import CollectorResult


class SkillCollectorProtocol(Protocol):
    """Protocol for collecting a fresh skill catalog rooted at a workspace."""

    def __call__(self, project_root: Path) -> CollectorResult:
        """Collect fresh skill catalog records for project_root.

        Args:
            project_root: Resolved workspace or repository root directory.

        Returns:
            CollectorResult describing collected skills or collection failure.
        """
        ...
