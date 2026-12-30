"""Immutable domain models and enums for canonical OpenCode skill metadata."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from typing import TYPE_CHECKING, Final, assert_never

if TYPE_CHECKING:
    from collections.abc import Mapping


class SkillName(str):
    """Validated canonical OpenCode skill identifier."""

    __slots__ = ()


TAG_GROUPS: Final[tuple[str, ...]] = (
    "actions",
    "inputs",
    "outputs",
    "topics",
    "environments",
    "constraints",
)

OPTIONAL_FIELDS: Final[frozenset[str]] = frozenset(
    {"version", "license", "compatibility", "metadata", "permission"}
)


class SkillRole(StrEnum):
    """Selection role classifying how a skill participates in task execution."""

    OWNER = "owner"
    SUPPORT = "support"
    REFERENCE = "reference"


class SkillClass(StrEnum):
    """Canonical five-class skill taxonomy enforced across the OpenCode repository."""

    OPERATION = "operation"
    DELEGATED = "delegated"
    INLINE = "inline"
    PLANNING = "planning"
    DOCUMENTATION = "documentation"

    @property
    def is_active(self) -> bool:
        """Whether this class represents an active execution skill."""
        match self:
            case SkillClass.OPERATION | SkillClass.DELEGATED | SkillClass.INLINE:
                return True
            case SkillClass.PLANNING | SkillClass.DOCUMENTATION:
                return False
            case _:
                assert_never(self)

    @property
    def is_passive(self) -> bool:
        """Whether this class represents a passive reference skill."""
        return not self.is_active


def _empty_mapping() -> Mapping[str, object]:
    return MappingProxyType({})


@dataclass(frozen=True, slots=True, kw_only=True)
class SelectionTags:
    """Grouped selection tags used for deterministic skill routing.

    Attributes:
        actions: Canonical action verbs owned or supported by the skill.
        inputs: Input artifacts or subjects consumed by the skill.
        outputs: Output artifacts or outcomes produced by the skill.
        topics: Domain concepts covered by the skill.
        environments: Runtimes, platforms, or repository areas targeted by the skill.
        constraints: Explicit execution or boundary constraints.
    """

    actions: tuple[str, ...] = ()
    inputs: tuple[str, ...] = ()
    outputs: tuple[str, ...] = ()
    topics: tuple[str, ...] = ()
    environments: tuple[str, ...] = ()
    constraints: tuple[str, ...] = ()

    @property
    def non_empty_groups(self) -> tuple[tuple[str, tuple[str, ...]], ...]:
        """Pairs of `(group_name, values)` for every populated tag group."""
        pairs = (
            ("actions", self.actions),
            ("inputs", self.inputs),
            ("outputs", self.outputs),
            ("topics", self.topics),
            ("environments", self.environments),
            ("constraints", self.constraints),
        )
        return tuple((name, values) for name, values in pairs if values)


@dataclass(frozen=True, slots=True, kw_only=True)
class SelectionProfile:
    """Canonical `selection` block defining a skill's routing surface.

    Attributes:
        role: Selection role (`owner`, `support`, or `reference`).
        tags: Grouped selection tags with at least one populated group.
        aliases: Optional alternate trigger phrases resolving to the skill.
        use_when: Optional positive invocation conditions.
        not_for: Optional negative discrimination boundaries.
        supports: Optional canonical names of skills assisted by this skill.
    """

    role: SkillRole
    tags: SelectionTags
    aliases: tuple[str, ...] = ()
    use_when: tuple[str, ...] = ()
    not_for: tuple[str, ...] = ()
    supports: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class SkillMetadata:
    """Normalized frontmatter metadata for one repository-managed skill.

    Attributes:
        name: Canonical lowercase hyphenated skill identifier matching its directory.
        description: Single-line trigger description (<= 1024 characters).
        selection: Normalized selection routing profile.
        skill_class: Canonical five-class skill classification.
        version: Optional trimmed version label (<= 64 characters).
        license: Optional trimmed license label (<= 128 characters).
        compatibility: Optional trimmed compatibility note (<= 256 characters).
        permission: Optional trimmed permission note (<= 256 characters).
        metadata: Read-only mapping of optional free-form metadata pairs.
    """

    name: str
    description: str
    selection: SelectionProfile
    skill_class: SkillClass
    version: str | None = None
    license: str | None = None
    compatibility: str | None = None
    permission: str | None = None
    metadata: Mapping[str, object] = field(default_factory=_empty_mapping)

    def __post_init__(self) -> None:
        """Freeze the metadata mapping with a defensive read-only proxy."""
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True, slots=True, kw_only=True)
class SkillValidationResult:
    """Outcome of validating one `SKILL.md` file's frontmatter.

    Attributes:
        errors: Tuple of deterministic validation diagnostics (empty when valid).
    """

    errors: tuple[str, ...] = ()

    @property
    def valid(self) -> bool:
        """Whether frontmatter validation succeeded with zero errors."""
        return not self.errors
