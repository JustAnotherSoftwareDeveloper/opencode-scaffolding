"""Injectable collaborator protocols for deterministic plan-audit orchestration."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from lib.skill_catalog import CollectionOutput, SkillClass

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


class HashFileProtocol(Protocol):
    """Protocol for computing a lowercase SHA-256 hex digest for a file path."""

    def __call__(self, path: Path) -> str:
        """Return the lowercase hexadecimal SHA-256 digest for path.

        Args:
            path: Regular file path to hash.

        Returns:
            64-character lowercase hexadecimal SHA-256 digest.
        """
        ...


class CatalogCollectProtocol(Protocol):
    """Protocol for invoking offline OpenCode skill catalog discovery."""

    def __call__(
        self,
        *,
        project_root: Path | None = None,
        config_dir: Path | None = None,
        home_dir: Path | None = None,
        system_dir: Path | None = None,
        class_filters: Sequence[str | SkillClass] = (),
    ) -> CollectionOutput:
        """Discover and filter the deduplicated skill catalog.

        Args:
            project_root: Resolved workspace or project root directory.
            config_dir: Optional global OpenCode config directory override.
            home_dir: Optional user home directory override.
            system_dir: Optional system config directory override.
            class_filters: Optional skill classes to retain.

        Returns:
            Immutable CollectionOutput produced by skill catalog discovery.
        """
        ...
