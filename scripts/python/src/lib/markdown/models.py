"""Immutable domain models and enums for Markdown and frontmatter facts."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping


class LinkForm(StrEnum):
    """Syntactic form of an extracted Markdown link target."""

    INLINE = "inline"
    DEFINITION = "definition"
    REFERENCE = "reference"
    SHORTCUT = "shortcut"


class IgnoredTargetReason(StrEnum):
    """Classification explaining why a link target is not a local file path."""

    EMPTY = "empty"
    FRAGMENT = "fragment"
    URI = "uri"
    ABSOLUTE = "absolute"
    IMAGE = "image"


@dataclass(frozen=True, slots=True, kw_only=True)
class FrontmatterResult:
    """Parsed YAML frontmatter mapping paired with the remaining Markdown body.

    Attributes:
        data: Read-only top-level frontmatter mapping, or None if no opening fence
            was present.
        body: Markdown text following the closing frontmatter delimiter (or full input
            when no frontmatter block is present).
        body_offset: Zero-based character offset where body starts in the source text.
        raw_yaml: Raw YAML slice between delimiters, or None when absent.
    """

    data: Mapping[str, object] | None
    body: str
    body_offset: int
    raw_yaml: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class LinkTarget:
    """Single live Markdown link target with its 1-based line number and syntax form.

    Attributes:
        line: One-based line number of the link target in the source document.
        target: Extracted raw link destination string.
        is_image: Whether the link syntax used image prefix `!`.
        form: Syntactic link form (`inline`, `definition`, `reference`, or `shortcut`).
    """

    line: int
    target: str
    is_image: bool
    form: LinkForm


@dataclass(frozen=True, slots=True, kw_only=True)
class InlineCodeSpan:
    """Single inline code span extracted from live Markdown prose.

    Attributes:
        line: One-based line number where the opening backtick fence starts.
        text: Unquoted inner text of the inline code span.
    """

    line: int
    text: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ReferenceDefinition:
    """Single Markdown reference-link definition in live prose.

    Attributes:
        line: One-based line number of the reference target.
        label: Normalized case-folded link label.
        target: Unwrapped destination string.
    """

    line: int
    label: str
    target: str


@dataclass(frozen=True, slots=True, kw_only=True)
class MarkdownHeading:
    """Single ATX Markdown heading outside fenced code blocks.

    Attributes:
        level: Heading depth from 1 (`#`) through 6 (`######`).
        title: Trimmed heading text without leading `#` markers.
        line: One-based line number of the heading.
        start_offset: Zero-based character offset of the start of the heading line.
        end_offset: Zero-based character offset immediately after the heading line.
    """

    level: int
    title: str
    line: int
    start_offset: int
    end_offset: int
