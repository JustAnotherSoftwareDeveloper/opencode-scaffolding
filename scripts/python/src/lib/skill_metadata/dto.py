"""Pydantic v2 edge DTOs and wire serializers for canonical skill metadata."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Annotated, ClassVar

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .models import (
    SelectionProfile,
    SelectionTags,
    SkillClass,
    SkillMetadata,
    SkillRole,
)

if TYPE_CHECKING:
    from .models import SkillValidationResult

_CANONICAL_NAME_PATTERN = r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$"
_SINGLE_LINE_TEXT_PATTERN = r"^\S(?:[^\r\n]*\S)?$"
_NAME_RE = re.compile(_CANONICAL_NAME_PATTERN)

SingleLineText128 = Annotated[
    str,
    Field(min_length=1, max_length=128, pattern=_SINGLE_LINE_TEXT_PATTERN),
]
CanonicalSkillName = Annotated[
    str,
    Field(min_length=1, max_length=128, pattern=_CANONICAL_NAME_PATTERN),
]


def _check_unique_items(values: list[str] | None, field_name: str) -> None:
    if values is None:
        return
    if len(set(values)) != len(values):
        raise ValueError(f"{field_name} must not contain duplicate items")


class SelectionTagsDTO(BaseModel):
    """Pydantic boundary validator for `selection.tags`."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        frozen=True, extra="forbid", strict=True
    )

    actions: list[SingleLineText128] | None = Field(
        default=None,
        min_length=1,
        max_length=32,
    )
    inputs: list[SingleLineText128] | None = Field(
        default=None,
        min_length=1,
        max_length=32,
    )
    outputs: list[SingleLineText128] | None = Field(
        default=None,
        min_length=1,
        max_length=32,
    )
    topics: list[SingleLineText128] | None = Field(
        default=None,
        min_length=1,
        max_length=32,
    )
    environments: list[SingleLineText128] | None = Field(
        default=None,
        min_length=1,
        max_length=32,
    )
    constraints: list[SingleLineText128] | None = Field(
        default=None,
        min_length=1,
        max_length=32,
    )

    @model_validator(mode="after")
    def _validate_groups(self) -> SelectionTagsDTO:
        groups = {
            "actions": self.actions,
            "inputs": self.inputs,
            "outputs": self.outputs,
            "topics": self.topics,
            "environments": self.environments,
            "constraints": self.constraints,
        }
        if not any(values is not None for values in groups.values()):
            raise ValueError("selection.tags must include at least one tag group")
        for group_name, values in groups.items():
            _check_unique_items(values, f"selection.tags.{group_name}")
        return self

    def to_domain(self) -> SelectionTags:
        """Convert validated edge tags into an immutable SelectionTags value object."""
        return SelectionTags(
            actions=tuple(self.actions or ()),
            inputs=tuple(self.inputs or ()),
            outputs=tuple(self.outputs or ()),
            topics=tuple(self.topics or ()),
            environments=tuple(self.environments or ()),
            constraints=tuple(self.constraints or ()),
        )


class SelectionProfileDTO(BaseModel):
    """Pydantic boundary validator for `selection` frontmatter."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        frozen=True, extra="forbid", strict=True
    )

    role: SkillRole = Field(strict=False)
    tags: SelectionTagsDTO
    aliases: list[SingleLineText128] | None = Field(
        default=None,
        min_length=1,
        max_length=32,
    )
    use_when: list[SingleLineText128] | None = Field(
        default=None,
        min_length=1,
        max_length=32,
    )
    not_for: list[SingleLineText128] | None = Field(
        default=None,
        min_length=1,
        max_length=32,
    )
    supports: list[CanonicalSkillName] | None = Field(
        default=None,
        min_length=1,
        max_length=32,
    )

    @model_validator(mode="after")
    def _validate_lists(self) -> SelectionProfileDTO:
        _check_unique_items(self.aliases, "selection.aliases")
        _check_unique_items(self.use_when, "selection.use_when")
        _check_unique_items(self.not_for, "selection.not_for")
        _check_unique_items(self.supports, "selection.supports")
        return self

    def to_domain(self) -> SelectionProfile:
        """Convert validated edge selection data into an immutable SelectionProfile."""
        return SelectionProfile(
            role=self.role,
            tags=self.tags.to_domain(),
            aliases=tuple(self.aliases or ()),
            use_when=tuple(self.use_when or ()),
            not_for=tuple(self.not_for or ()),
            supports=tuple(self.supports or ()),
        )


class SkillMetadataDTO(BaseModel):
    """Pydantic boundary validator mirroring `skill-selection.schema.json`."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        frozen=True,
        extra="forbid",
        strict=True,
        populate_by_name=False,
    )

    name: CanonicalSkillName
    description: Annotated[
        str,
        Field(min_length=1, max_length=1024, pattern=_SINGLE_LINE_TEXT_PATTERN),
    ]
    selection: SelectionProfileDTO
    skill_class: SkillClass = Field(alias="class", strict=False)
    version: Annotated[
        str | None,
        Field(
            default=None, min_length=1, max_length=64, pattern=_SINGLE_LINE_TEXT_PATTERN
        ),
    ] = None
    license: Annotated[
        str | None,
        Field(
            default=None,
            min_length=1,
            max_length=128,
            pattern=_SINGLE_LINE_TEXT_PATTERN,
        ),
    ] = None
    compatibility: Annotated[
        str | None,
        Field(
            default=None,
            min_length=1,
            max_length=256,
            pattern=_SINGLE_LINE_TEXT_PATTERN,
        ),
    ] = None
    permission: Annotated[
        str | None,
        Field(
            default=None,
            min_length=1,
            max_length=256,
            pattern=_SINGLE_LINE_TEXT_PATTERN,
        ),
    ] = None
    metadata: dict[str, object] | None = None

    @model_validator(mode="after")
    def _reject_self_support(self) -> SkillMetadataDTO:
        if self.selection.supports and self.name in self.selection.supports:
            raise ValueError(
                f"selection.supports must not reference self ({self.name!r})"
            )
        return self

    def to_domain(self) -> SkillMetadata:
        """Convert validated edge metadata into an immutable SkillMetadata entity."""
        return SkillMetadata(
            name=self.name,
            description=self.description,
            selection=self.selection.to_domain(),
            skill_class=self.skill_class,
            version=self.version,
            license=self.license,
            compatibility=self.compatibility,
            permission=self.permission,
            metadata=self.metadata or {},
        )


def serialize_selection_profile(profile: SelectionProfile) -> dict[str, object]:
    """Serialize a SelectionProfile domain model to its canonical wire dict.

    Args:
        profile: Immutable selection profile value object.

    Returns:
        JSON-serializable dictionary omitting empty optional lists.
    """
    payload: dict[str, object] = {
        "role": str(profile.role),
        "tags": {
            group: list(values) for group, values in profile.tags.non_empty_groups
        },
    }
    if profile.aliases:
        payload["aliases"] = list(profile.aliases)
    if profile.use_when:
        payload["use_when"] = list(profile.use_when)
    if profile.not_for:
        payload["not_for"] = list(profile.not_for)
    if profile.supports:
        payload["supports"] = list(profile.supports)
    return payload


def serialize_skill_metadata(meta: SkillMetadata) -> dict[str, object]:
    """Serialize a SkillMetadata domain entity to its canonical wire dictionary.

    Args:
        meta: Immutable skill metadata entity.

    Returns:
        JSON-serializable dictionary matching the `SKILL.md` frontmatter contract.
    """
    payload: dict[str, object] = {
        "name": meta.name,
        "description": meta.description,
        "selection": serialize_selection_profile(meta.selection),
        "class": str(meta.skill_class),
    }
    if meta.version is not None:
        payload["version"] = meta.version
    if meta.license is not None:
        payload["license"] = meta.license
    if meta.compatibility is not None:
        payload["compatibility"] = meta.compatibility
    if meta.permission is not None:
        payload["permission"] = meta.permission
    if meta.metadata:
        payload["metadata"] = dict(meta.metadata)
    return payload


def serialize_validation_result(result: SkillValidationResult) -> dict[str, object]:
    """Serialize a SkillValidationResult to the frozen CLI JSON envelope.

    Args:
        result: File validation result containing error diagnostics.

    Returns:
        Dictionary with `valid` boolean and `errors` list of strings.
    """
    return {
        "valid": result.valid,
        "errors": list(result.errors),
    }


def is_canonical_skill_name(value: str) -> bool:
    """Check whether value satisfies the canonical skill name grammar and length cap.

    Args:
        value: Candidate skill name string.

    Returns:
        True when value is 1..128 characters matching `^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$`.
    """
    return 1 <= len(value) <= 128 and _NAME_RE.match(value) is not None
