"""Immutable Python 3.12+ domain models for OpenCode skill discovery."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum, StrEnum
from types import MappingProxyType
from typing import TYPE_CHECKING, Final, NamedTuple

from lib.skill_metadata import serialize_selection_profile

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from lib.skill_metadata import SelectionProfile, SkillClass


class SourceTier(IntEnum):
    """Ordered OpenCode V2 discovery tiers where higher values take precedence."""

    ARCHIVE = 10
    CLAUDE = 20
    AGENTS = 30
    SYSTEM_AND_GLOBAL = 40
    PROJECT_OPENCODE = 50
    CONFIG = 60
    EXTRA = 70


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
    """Total-order precedence tuple where higher values strictly win.

    Attributes:
        tier: Coarse discovery tier rank from `SourceTier`.
        depth: Directory ancestor depth (0 for global/system/config/extra roots).
        order: Intra-tier tie-breaker preserving declaration or folder order.
    """

    tier: int
    depth: int
    order: int


_SCOPE_DEFAULT_PRECEDENCE: Final[Mapping[SourceScope, PrecedenceKey]] = (
    MappingProxyType(
        {
            SourceScope.ARCHIVE: PrecedenceKey(SourceTier.ARCHIVE, 0, 0),
            SourceScope.CLAUDE_GLOBAL: PrecedenceKey(SourceTier.CLAUDE, 0, 0),
            SourceScope.CLAUDE_PROJECT: PrecedenceKey(SourceTier.CLAUDE, 1, 0),
            SourceScope.AGENTS_GLOBAL: PrecedenceKey(SourceTier.AGENTS, 0, 0),
            SourceScope.AGENTS_PROJECT: PrecedenceKey(SourceTier.AGENTS, 1, 0),
            SourceScope.SYSTEM: PrecedenceKey(SourceTier.SYSTEM_AND_GLOBAL, 0, 0),
            # SYSTEM claims order 0 (skill/) and 1 (skills/) in SYSTEM_AND_GLOBAL,
            # so OPENCODE_GLOBAL starts at order 2 to strictly outrank system roots.
            SourceScope.OPENCODE_GLOBAL: PrecedenceKey(
                SourceTier.SYSTEM_AND_GLOBAL, 0, 2
            ),
            SourceScope.OPENCODE_PROJECT: PrecedenceKey(
                SourceTier.PROJECT_OPENCODE, 1, 0
            ),
            SourceScope.CONFIG: PrecedenceKey(SourceTier.CONFIG, 0, 0),
            SourceScope.EXTRA: PrecedenceKey(SourceTier.EXTRA, 0, 0),
        }
    )
)

_LABEL_TO_SCOPE: Final[Mapping[str, SourceScope]] = MappingProxyType(
    {
        "archive": SourceScope.ARCHIVE,
        "global": SourceScope.OPENCODE_GLOBAL,
        "system": SourceScope.SYSTEM,
        "project": SourceScope.OPENCODE_PROJECT,
        "config": SourceScope.CONFIG,
        "extra": SourceScope.EXTRA,
    }
)


def default_precedence_for_scope(scope: SourceScope) -> PrecedenceKey:
    """Return the canonical default precedence key for a discovery scope.

    Args:
        scope: OpenCode V2 source scope enum member.

    Returns:
        Default PrecedenceKey assigned to scope when no explicit rank is given.
    """
    return _SCOPE_DEFAULT_PRECEDENCE[scope]


def scope_for_source_label(label: str) -> SourceScope:
    """Map a short source label string to its default SourceScope.

    Args:
        label: Source label such as `global`, `project`, `system`, or `extra`.

    Returns:
        Corresponding SourceScope, defaulting to SourceScope.EXTRA for unknown labels.
    """
    return _LABEL_TO_SCOPE.get(label, SourceScope.EXTRA)


@dataclass(frozen=True, slots=True, kw_only=True)
class SkillSource:
    """One filesystem root scheduled for OpenCode V2 skill discovery.

    Attributes:
        root: Filesystem path to scan (preserved without resolving symlinks).
        scope: Discovery scope classifying the root's tier.
        source_label: Short wire label emitted in skill records (`project`, `global`).
        precedence: Total-order precedence key applied to skills from this root.
        origin: Diagnostic origin string identifying where the root came from.
    """

    root: Path
    scope: SourceScope
    source_label: str
    precedence: PrecedenceKey
    origin: str = ""


@dataclass(frozen=True, slots=True, kw_only=True)
class DiscoveredSkillFile:
    """One skill Markdown file located inside a search root.

    Attributes:
        skill_id: Directory name or standalone file stem identifying the skill.
        path: Canonical resolved path to the skill Markdown file.
        logical_path: Un-resolved path relative to the source root as traversed.
        skill_format: On-disk layout (`directory` or `standalone`).
    """

    skill_id: str
    path: Path
    logical_path: Path
    skill_format: SkillFormat


def _empty_metadata() -> Mapping[str, object]:
    return MappingProxyType({})


@dataclass(frozen=True, slots=True, kw_only=True)
class Skill:
    """One immutable normalized skill catalog record.

    Attributes:
        id: Canonical discovery identifier (directory name or standalone stem).
        name: Human-readable or canonical frontmatter skill name.
        description: Trigger description text.
        selection: Normalized routing profile for strict repo skills, or None.
        class_: Canonical five-class skill classification, or None for external skills.
        path: Canonical string path to the skill Markdown file.
        source: Short wire source label (`project`, `global`, `config`, `extra`).
        scope: Discovery scope of the winning source root.
        skill_format: On-disk layout (`directory` or `standalone`).
        autoinvoke: Whether models may invoke the skill automatically.
        version: Optional version label string.
        license: Optional license identifier string.
        compatibility: Optional compatibility note string.
        permission: Optional permission note string.
        metadata: Read-only mapping of optional free-form frontmatter metadata.
    """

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
    metadata: Mapping[str, object] = field(default_factory=_empty_metadata)

    def __post_init__(self) -> None:
        """Freeze metadata mapping so skill records remain deeply immutable."""
        if not isinstance(self.metadata, MappingProxyType):
            object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    def to_dict(self) -> dict[str, object]:
        """Project canonical wire JSON keys plus authored optional metadata.

        Returns:
            JSON-serializable dictionary matching the frozen `collect-skills` schema.
        """
        return serialize_skill(self)


def serialize_skill(skill: Skill) -> dict[str, object]:
    """Serialize a Skill record into its canonical `collect-skills` wire dictionary.

    Args:
        skill: Immutable Skill catalog record to serialize.

    Returns:
        JSON-serializable dictionary containing core keys and any non-empty
        optional metadata fields.
    """
    result: dict[str, object] = {
        "id": skill.id,
        "name": skill.name,
        "description": skill.description,
        "selection": (
            serialize_selection_profile(skill.selection)
            if skill.selection is not None
            else {}
        ),
        "class": skill.class_.value if skill.class_ is not None else "",
        "path": skill.path,
        "source": skill.source,
    }
    if not skill.autoinvoke:
        result["autoinvoke"] = False
    if skill.version:
        result["version"] = skill.version
    if skill.license:
        result["license"] = skill.license
    if skill.compatibility:
        result["compatibility"] = skill.compatibility
    if skill.permission:
        result["permission"] = skill.permission
    if skill.metadata:
        result["metadata"] = dict(skill.metadata)
    return result


@dataclass(frozen=True, slots=True, kw_only=True)
class CollectionOutput:
    """Immutable result of one skill catalog collection run.

    Attributes:
        json_text: Compact JSON string encoding the resolved skill list.
        skills: Tuple of winning (and optionally filtered) Skill records.
        warnings: Tuple of precedence-shadowing warnings emitted during indexing.
        diagnostics: Tuple of non-fatal discovery and traversal diagnostics.
    """

    json_text: str
    skills: tuple[Skill, ...]
    warnings: tuple[str, ...]
    diagnostics: tuple[str, ...]
