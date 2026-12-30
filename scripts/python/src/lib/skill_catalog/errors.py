"""Typed domain exception hierarchy for skill catalog discovery."""

from __future__ import annotations

from pathlib import Path


class CatalogDiscoveryError(ValueError):
    """Base error raised when skill discovery fails closed."""


class SearchRootError(CatalogDiscoveryError):
    """Raised when a skill search root or symlink cannot be traversed safely."""

    def __init__(self, root: Path, reason: str) -> None:
        """Initialize with the offending path and failure reason."""
        self.root = root
        self.reason = reason
        super().__init__(f"{root}: {reason}")


class ConfigSourceError(CatalogDiscoveryError):
    """Raised when an OpenCode config file has invalid JSONC or skills data."""

    def __init__(self, config_path: Path, reason: str) -> None:
        """Initialize with the failing config path and failure reason."""
        self.config_path = config_path
        self.reason = reason
        super().__init__(f"{config_path}: invalid skills config: {reason}")


class MalformedSkillError(CatalogDiscoveryError):
    """Raised when a discovered skill file has invalid frontmatter or schema."""

    def __init__(self, skill_path: Path, reason: str) -> None:
        """Initialize with the offending skill path and validation reason."""
        self.skill_path = skill_path
        self.reason = reason
        super().__init__(f"{skill_path}: invalid skill metadata: {reason}")


class SkillCollisionError(CatalogDiscoveryError):
    """Raised when equal-precedence skills resolve to the same ID."""

    def __init__(self, skill_id: str, paths: tuple[str, ...]) -> None:
        """Initialize with the colliding skill ID and conflicting paths."""
        self.skill_id = skill_id
        self.paths = paths
        joined = " and ".join(paths)
        super().__init__(
            f"conflicting equal-precedence skills with id {skill_id!r}: "
            f"{joined}"
        )


class UnresolvedSupportError(CatalogDiscoveryError):
    """Raised when a skill declares a ``supports`` target that is missing."""

    def __init__(self, skill_id: str, target: str) -> None:
        """Initialize with the declaring skill ID and missing target ID."""
        self.skill_id = skill_id
        self.target = target
        super().__init__(
            f"skill {skill_id!r} supports unresolved skill {target!r}"
        )
