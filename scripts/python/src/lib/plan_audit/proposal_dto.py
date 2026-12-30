"""Pydantic v2 boundary DTO and immutable metadata model for PROPOSAL.md."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import TYPE_CHECKING, ClassVar, Final

from pydantic import BaseModel, ConfigDict, Field, ValidationError

if TYPE_CHECKING:
    from collections.abc import Mapping

REQUIRED_FRONTMATTER: Final[tuple[str, ...]] = (
    "title",
    "slug",
    "created",
    "created-at",
    "status",
    "readiness",
    "source-documents",
)
VALID_READINESS: Final[tuple[str, ...]] = (
    "not-ready",
    "review-ready",
    "decision-ready",
)


class ProposalFrontmatterDTO(BaseModel):
    """Strict Pydantic v2 boundary DTO for PROPOSAL.md YAML frontmatter."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="ignore",
        frozen=True,
        populate_by_name=True,
        strict=True,
    )

    title: str | None = None
    slug: str | None = None
    created: str | int | date | None = None
    created_at: str | int | datetime | None = Field(default=None, alias="created-at")
    status: str | None = None
    readiness: str | None = None
    source_documents: list[str] | None = Field(default=None, alias="source-documents")

    def to_metadata(self, *, declared_sources: tuple[str, ...]) -> ProposalMetadata:
        """Convert this validated DTO into an immutable ProposalMetadata record.

        Args:
            declared_sources: Validated workspace-relative source-document paths.

        Returns:
            Immutable ProposalMetadata summarizing extracted proposal fields.
        """
        return ProposalMetadata(
            title=self.title,
            slug=self.slug,
            status=self.status,
            readiness=self.readiness,
            source_documents=declared_sources,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class ProposalMetadata:
    """Immutable core summary of validated PROPOSAL.md frontmatter metadata.

    Attributes:
        title: Proposal title string, or None when absent.
        slug: Proposal slug identifier, or None when absent.
        status: Proposal workflow status string, or None when absent.
        readiness: Proposal readiness classification, or None when absent.
        source_documents: Validated workspace-relative source paths.
    """

    title: str | None = None
    slug: str | None = None
    status: str | None = None
    readiness: str | None = None
    source_documents: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        """Serialize metadata into the frozen plan-audit wire mapping keys.

        Returns:
            Dictionary keyed by title, slug, status, readiness, and
            source-documents.
        """
        return {
            "title": self.title,
            "slug": self.slug,
            "status": self.status,
            "readiness": self.readiness,
            "source-documents": self.source_documents,
        }


def validate_proposal_frontmatter_dto(
    data: Mapping[str, object],
) -> tuple[ProposalFrontmatterDTO | None, str | None]:
    """Validate raw frontmatter mapping against ProposalFrontmatterDTO.

    Args:
        data: Mapping parsed from PROPOSAL.md YAML frontmatter.

    Returns:
        Tuple of `(dto, error_message)` where exactly one element is non-None.
    """
    try:
        dto = ProposalFrontmatterDTO.model_validate(dict(data))
    except ValidationError as exc:
        return None, str(exc)
    return dto, None
