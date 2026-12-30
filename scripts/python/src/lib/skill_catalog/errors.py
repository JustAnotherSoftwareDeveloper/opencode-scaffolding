"""Typed domain exception hierarchy for skill catalog discovery."""

from __future__ import annotations

from typing import TYPE_CHECKING

from lib.errors import OpenCodeScriptError

if TYPE_CHECKING:
    from pathlib import Path


class CatalogDiscoveryError(OpenCodeScriptError):
    """Base error raised when skill discovery fails closed."""


class SearchRootError(CatalogDiscoveryError):
    """Raised when a skill search root or symlink cannot be traversed safely.

    Attributes:
        root: Offending filesystem root or entry path.
        reason: Concise explanation of why traversal failed.
    """

    def __init__(self, root: Path, reason: str) -> None:
        """Initialize a search root traversal error.

        Args:
            root: Offending filesystem root or entry path.
            reason: Concise explanation of why traversal failed.
        """
        self.root = root
        self.reason = reason
        super().__init__(f"{root}: {reason}")


class ConfigSourceError(CatalogDiscoveryError):
    """Raised when an OpenCode config file contains invalid JSONC or skills data.

    Attributes:
        config_path: Path to the failing OpenCode configuration file.
        reason: Concise explanation of the parsing or schema error.
    """

    def __init__(self, config_path: Path, reason: str) -> None:
        """Initialize a config source parsing error.

        Args:
            config_path: Path to the failing OpenCode configuration file.
            reason: Concise explanation of the parsing or schema error.
        """
        self.config_path = config_path
        self.reason = reason
        super().__init__(f"{config_path}: invalid skills config: {reason}")


class MalformedSkillError(CatalogDiscoveryError):
    """Raised when a discovered skill file has invalid frontmatter or metadata.

    Attributes:
        skill_path: Path to the malformed skill Markdown file.
        reason: Concise explanation of the metadata defect.
    """

    def __init__(self, skill_path: Path, reason: str) -> None:
        """Initialize a malformed skill error.

        Args:
            skill_path: Path to the malformed skill Markdown file.
            reason: Concise explanation of the metadata defect.
        """
        self.skill_path = skill_path
        self.reason = reason
        super().__init__(f"{skill_path}: invalid skill metadata: {reason}")


class SkillCollisionError(CatalogDiscoveryError):
    """Raised when equal-precedence skills resolve to the same skill ID.

    Attributes:
        skill_id: Conflicting skill identifier.
        paths: Tuple of colliding skill file paths sharing the top precedence.
    """

    def __init__(self, skill_id: str, paths: tuple[str, ...]) -> None:
        """Initialize an equal-precedence skill collision error.

        Args:
            skill_id: Conflicting skill identifier.
            paths: Tuple of colliding skill file paths sharing the top precedence.
        """
        self.skill_id = skill_id
        self.paths = paths
        joined = " and ".join(paths)
        super().__init__(
            f"conflicting equal-precedence skills with id {skill_id!r}: {joined}"
        )


class UnresolvedSupportError(CatalogDiscoveryError):
    """Raised when a skill declares a `supports` target missing from the catalog.

    Attributes:
        skill_id: Identifier of the skill declaring the support relationship.
        target: Missing target skill identifier referenced in `selection.supports`.
    """

    def __init__(self, skill_id: str, target: str) -> None:
        """Initialize an unresolved support target error.

        Args:
            skill_id: Identifier of the skill declaring the support relationship.
            target: Missing target skill identifier referenced in `selection.supports`.
        """
        self.skill_id = skill_id
        self.target = target
        super().__init__(f"skill {skill_id!r} supports unresolved skill {target!r}")
