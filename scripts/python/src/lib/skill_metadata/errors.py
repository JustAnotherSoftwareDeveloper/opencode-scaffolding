"""Domain exceptions for canonical skill metadata parsing and validation."""

from __future__ import annotations

from lib.errors import OpenCodeScriptError


class SkillMetadataError(OpenCodeScriptError):
    """Raised when skill frontmatter violates the canonical skill metadata contract."""
