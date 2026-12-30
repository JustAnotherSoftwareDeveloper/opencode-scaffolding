"""Immutable Python 3.12+ domain models for OpenCode skill discovery."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import Any, NamedTuple

from lib.skill_metadata import SelectionProfile

from .skill_class import SkillClass

TIER_ARCHIVE = 10
TIER_CLAUDE = 20
TIER_AGENTS = 30
TIER_SYSTEM_AND_GLOBAL = 40
TIER_PROJECT_OPENCODE = 50
TIER_CONFIG = 60
TIER_EXTRA = 70


class SourceScope(StrEnum):
    """OpenCode V2 skill discovery scopes from lowest to highest tier."""

    ARCHIVE = "archive"
    CLAUDE_GLOBAL = "claude_global"
    CLAUDE_PROJECT = "claude_project"
    AGENTS_GLOBAL = "agents_global"
    AGENTS_PROJECT = "agents_project"
    SYSTEM = "system"
    OPENCODE_GLOBAL = "opencode_global"
    OPENCODE_PROJECT = "opencode_project"
    CONFIG = "config"
    EXTRA = "extra"


class SkillFormat(StrEnum):
    """Supported OpenCode V2 on-disk skill layouts."""

    DIRECTORY = "directory"
    STANDALONE = "standalone"


class PrecedenceKey(NamedTuple):
    """Total-order precedence tuple where higher values strictly win."""

    tier: int
    depth: int
    order: int


_SCOPE_DEFAULT_PRECEDENCE: dict[SourceScope, PrecedenceKey] = {
    SourceScope.ARCHIVE: PrecedenceKey(TIER_ARCHIVE, 0, 0),
    SourceScope.CLAUDE_GLOBAL: PrecedenceKey(TIER_CLAUDE, 0, 0),
    SourceScope.CLAUDE_PROJECT: PrecedenceKey(TIER_CLAUDE, 1, 0),
    SourceScope.AGENTS_GLOBAL: PrecedenceKey(TIER_AGENTS, 0, 0),
    SourceScope.AGENTS_PROJECT: PrecedenceKey(TIER_AGENTS, 1, 0),
    SourceScope.SYSTEM: PrecedenceKey(TIER_SYSTEM_AND_GLOBAL, 0, 0),
    SourceScope.OPENCODE_GLOBAL: PrecedenceKey(TIER_SYSTEM_AND_GLOBAL, 0, 2),
    SourceScope.OPENCODE_PROJECT: PrecedenceKey(TIER_PROJECT_OPENCODE, 1, 0),
    SourceScope.CONFIG: PrecedenceKey(TIER_CONFIG, 0, 0),
    SourceScope.EXTRA: PrecedenceKey(TIER_EXTRA, 0, 0),
}


def default_precedence_for_scope(scope: SourceScope) -> PrecedenceKey:
    """Return the canonical default precedence key for *scope*."""
    return _SCOPE_DEFAULT_PRECEDENCE[scope]


@dataclass(frozen=True, slots=True, kw_only=True)
class SkillSource:
    """One filesystem root scheduled for OpenCode V2 skill discovery."""

    root: Path
    scope: SourceScope
    source_label: str
    precedence: PrecedenceKey
    origin: str = ""


@dataclass(frozen=True, slots=True, kw_only=True)
class DiscoveredSkillFile:
    """One skill Markdown file located inside a search root."""

    skill_id: str
    path: Path
    logical_path: Path
    skill_format: SkillFormat


def _empty_metadata() -> Mapping[str, Any]:
    return MappingProxyType({})


@dataclass(frozen=True, slots=True, kw_only=True)
class Skill:
    """One immutable normalized skill catalog record."""

    id: str
    name: str
    description: str = ""
    selection: SelectionProfile | None = None
    class_: SkillClass | None = None
    path: str = ""
    source: str = ""
    scope: SourceScope = SourceScope.EXTRA
    skill_format: SkillFormat = SkillFormat.DIRECTORY
    autoinvoke: bool = True
    version: str = ""
    license: str = ""
    compatibility: str = ""
    permission: str = ""
    metadata: Mapping[str, Any] = field(default_factory=_empty_metadata)

    def __post_init__(self) -> None:
        """Freeze metadata mapping so records remain deeply immutable."""
        if not isinstance(self.metadata, MappingProxyType):
            object.__setattr__(
                self, "metadata", MappingProxyType(dict(self.metadata))
            )

    def to_dict(self) -> dict[str, Any]:
        """Project canonical JSON keys plus authored optional metadata."""
        result: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "selection": self.selection.to_dict() if self.selection else {},
            "class": self.class_.value if self.class_ is not None else "",
            "path": self.path,
            "source": self.source,
        }
        if not self.autoinvoke:
            result["autoinvoke"] = False
        for key in ("version", "license", "compatibility", "permission"):
            value = getattr(self, key)
            if value:
                result[key] = value
        if self.metadata:
            result["metadata"] = dict(self.metadata)
        return result


@dataclass(frozen=True, slots=True, kw_only=True)
class CollectionOutput:
    """Immutable result of one skill catalog collection run."""

    json_text: str
    skills: tuple[Skill, ...]
    warnings: tuple[str, ...]
    diagnostics: tuple[str, ...]
