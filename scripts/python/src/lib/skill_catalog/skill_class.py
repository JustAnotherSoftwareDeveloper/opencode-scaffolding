"""Canonical SkillClass enumeration for OpenCode skills."""

from __future__ import annotations

from enum import StrEnum


class SkillClass(StrEnum):
    """Five canonical skill classes from the OpenCode skill taxonomy."""

    OPERATION = "operation"
    DELEGATED = "delegated"
    INLINE = "inline"
    PLANNING = "planning"
    DOCUMENTATION = "documentation"
