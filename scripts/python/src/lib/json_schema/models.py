"""Immutable data models for JSON Schema validation drafts and diagnostics."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class SchemaDraft(StrEnum):
    """Supported JSON Schema specification drafts."""

    DRAFT7 = "draft-07"
    DRAFT202012 = "draft-2020-12"


@dataclass(frozen=True, slots=True, kw_only=True)
class SchemaIssue:
    """Single deterministic validation issue reported by a JSON Schema validator.

    Attributes:
        path: Tuple of JSON instance path segments where the error occurred.
        message: Human-readable validation message from jsonschema.
    """

    path: tuple[str, ...]
    message: str

    @property
    def path_display(self) -> str:
        """Dotted path label using `<root>` when the failure sits at document root."""
        return ".".join(self.path) if self.path else "<root>"

    @property
    def formatted(self) -> str:
        """Canonical `path: message` text line matching CLI validation diagnostics."""
        return f"{self.path_display}: {self.message}"
