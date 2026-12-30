"""Pydantic v2 edge DTOs and shared validators for `selection` frontmatter."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Annotated, ClassVar, cast

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .models import SelectionProfile, SelectionTags, SkillRole

CANONICAL_NAME_PATTERN = r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$"
SINGLE_LINE_TEXT_PATTERN = r"^\S(?:[^\r\n]*\S)?$"

_TAG_GROUP_KEYS = frozenset(
    {"actions", "inputs", "outputs", "topics", "environments", "constraints"}
)
_SELECTION_KEYS = frozenset(
    {"role", "tags", "aliases", "use_when", "not_for", "supports"}
)

SingleLineText128 = Annotated[
    str,
    Field(min_length=1, max_length=128, pattern=SINGLE_LINE_TEXT_PATTERN),
]
CanonicalSkillName = Annotated[
    str,
    Field(min_length=1, max_length=128, pattern=CANONICAL_NAME_PATTERN),
]


def check_unique_items(values: list[str] | None, field_name: str) -> None:
    """Reject duplicate string entries in optional sequence fields.

    Args:
        values: Optional list of validated strings.
        field_name: Dotted frontmatter field path included in error diagnostics.

    Raises:
        ValueError: If values contains duplicate entries.
    """
    if values is None:
        return
    if len(set(values)) != len(values):
        raise ValueError(f"{field_name} must not contain duplicate items")


def reject_null_fields(
    data: object,
    allowed_fields: frozenset[str],
) -> object:
    """Reject explicit `null` values for known fields to match Draft-2020-12.

    Unknown keys are left untouched so Pydantic's `extra="forbid"` reports them
    directly.

    Args:
        data: Raw input object supplied to a Pydantic `before` model validator.
        allowed_fields: Wire-key names belonging to the target DTO.

    Returns:
        Unmodified input object when no known field is explicitly `None`.

    Raises:
        ValueError: If a known field is explicitly mapped to `None`.
    """
    if not isinstance(data, Mapping):
        return data
    typed = cast("Mapping[object, object]", data)
    for key, value in typed.items():
        if isinstance(key, str) and key in allowed_fields and value is None:
            raise ValueError(f"{key} must not be null")
    return typed


class SelectionTagsDTO(BaseModel):
    """Pydantic boundary validator for `selection.tags`."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        frozen=True, extra="forbid", strict=True
    )

    actions: list[SingleLineText128] | None = Field(
        default=None, min_length=1, max_length=32
    )
    inputs: list[SingleLineText128] | None = Field(
        default=None, min_length=1, max_length=32
    )
    outputs: list[SingleLineText128] | None = Field(
        default=None, min_length=1, max_length=32
    )
    topics: list[SingleLineText128] | None = Field(
        default=None, min_length=1, max_length=32
    )
    environments: list[SingleLineText128] | None = Field(
        default=None, min_length=1, max_length=32
    )
    constraints: list[SingleLineText128] | None = Field(
        default=None, min_length=1, max_length=32
    )

    @model_validator(mode="before")
    @classmethod
    def _reject_nulls(cls, data: object) -> object:
        return reject_null_fields(data, _TAG_GROUP_KEYS)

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
            check_unique_items(values, f"selection.tags.{group_name}")
        return self

    def to_domain(self) -> SelectionTags:
        """Convert validated edge tags into an immutable SelectionTags value object.

        Returns:
            Normalized immutable SelectionTags value object.
        """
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
        default=None, min_length=1, max_length=32
    )
    use_when: list[SingleLineText128] | None = Field(
        default=None, min_length=1, max_length=32
    )
    not_for: list[SingleLineText128] | None = Field(
        default=None, min_length=1, max_length=32
    )
    supports: list[CanonicalSkillName] | None = Field(
        default=None, min_length=1, max_length=32
    )

    @model_validator(mode="before")
    @classmethod
    def _reject_nulls(cls, data: object) -> object:
        return reject_null_fields(data, _SELECTION_KEYS)

    @model_validator(mode="after")
    def _validate_lists(self) -> SelectionProfileDTO:
        check_unique_items(self.aliases, "selection.aliases")
        check_unique_items(self.use_when, "selection.use_when")
        check_unique_items(self.not_for, "selection.not_for")
        check_unique_items(self.supports, "selection.supports")
        return self

    def to_domain(self) -> SelectionProfile:
        """Convert validated edge selection data into an immutable SelectionProfile.

        Returns:
            Normalized immutable SelectionProfile value object.
        """
        return SelectionProfile(
            role=self.role,
            tags=self.tags.to_domain(),
            aliases=tuple(self.aliases or ()),
            use_when=tuple(self.use_when or ()),
            not_for=tuple(self.not_for or ()),
            supports=tuple(self.supports or ()),
        )
