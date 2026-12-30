"""Root Pydantic v2 DTO and name grammar helper for canonical skill metadata."""

from __future__ import annotations

import re
from typing import Annotated, ClassVar

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .models import SkillClass, SkillMetadata
from .selection_dto import (
    CANONICAL_NAME_PATTERN,
    SINGLE_LINE_TEXT_PATTERN,
    CanonicalSkillName,
    SelectionProfileDTO,
    reject_null_fields,
)

_NAME_RE = re.compile(CANONICAL_NAME_PATTERN)

_METADATA_KEYS = frozenset(
    {
        "name",
        "description",
        "selection",
        "class",
        "version",
        "license",
        "compatibility",
        "permission",
        "metadata",
    }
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
        Field(min_length=1, max_length=1024, pattern=SINGLE_LINE_TEXT_PATTERN),
    ]
    selection: SelectionProfileDTO
    skill_class: SkillClass = Field(alias="class", strict=False)
    version: Annotated[
        str | None,
        Field(
            default=None,
            min_length=1,
            max_length=64,
            pattern=SINGLE_LINE_TEXT_PATTERN,
        ),
    ] = None
    license: Annotated[
        str | None,
        Field(
            default=None,
            min_length=1,
            max_length=128,
            pattern=SINGLE_LINE_TEXT_PATTERN,
        ),
    ] = None
    compatibility: Annotated[
        str | None,
        Field(
            default=None,
            min_length=1,
            max_length=256,
            pattern=SINGLE_LINE_TEXT_PATTERN,
        ),
    ] = None
    permission: Annotated[
        str | None,
        Field(
            default=None,
            min_length=1,
            max_length=256,
            pattern=SINGLE_LINE_TEXT_PATTERN,
        ),
    ] = None
    metadata: dict[str, object] | None = None

    @model_validator(mode="before")
    @classmethod
    def _reject_nulls(cls, data: object) -> object:
        return reject_null_fields(data, _METADATA_KEYS)

    @model_validator(mode="after")
    def _reject_self_support(self) -> SkillMetadataDTO:
        if self.selection.supports and self.name in self.selection.supports:
            raise ValueError(
                f"selection.supports must not reference self ({self.name!r})"
            )
        return self

    def to_domain(self) -> SkillMetadata:
        """Convert validated edge metadata into an immutable SkillMetadata entity.

        Returns:
            Normalized immutable SkillMetadata value object.
        """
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


def is_canonical_skill_name(value: str) -> bool:
    """Check whether value satisfies the canonical skill name grammar and length cap.

    Args:
        value: Candidate skill name string.

    Returns:
        True when value is 1..128 characters matching `^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$`.
    """
    return 1 <= len(value) <= 128 and _NAME_RE.match(value) is not None
