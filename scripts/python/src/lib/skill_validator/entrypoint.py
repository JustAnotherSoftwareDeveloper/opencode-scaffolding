"""Entrypoint SKILL.md parsing and unified metadata normalization.

Delegates YAML frontmatter parsing to `lib.markdown.parse_frontmatter` and canonical
schema + DTO validation to `lib.skill_metadata.normalize_skill_metadata`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from lib.fs import FileBoundaryError, FileReadError, read_utf8_text
from lib.markdown import FrontmatterError, parse_frontmatter
from lib.skill_metadata import SkillMetadataError, normalize_skill_metadata

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from lib.skill_metadata import SkillMetadata


@dataclass(frozen=True, slots=True, kw_only=True)
class ParsedEntrypoint:
    """Parsed frontmatter, normalized profile, and body facts for one `SKILL.md`.

    Attributes:
        text: Full UTF-8 text of the entrypoint file.
        data: Read-only top-level frontmatter mapping, or None on parse failure.
        profile: Validated SkillMetadata domain model, or None when invalid.
        profile_error: Metadata normalization error message, or None when valid.
        body: Markdown body following the closing delimiter, or None when frontmatter
            parsing failed before a body boundary could be determined.
        body_offset: Zero-based character offset where body begins in text.
        error: Frontmatter structural or YAML parse error message, or None.
    """

    text: str
    data: Mapping[str, object] | None
    profile: SkillMetadata | None
    profile_error: str | None
    body: str | None
    body_offset: int
    error: str | None


def parse_entrypoint_text(text: str) -> ParsedEntrypoint:
    """Parse raw `SKILL.md` text into frontmatter, metadata profile, and body facts.

    Args:
        text: Decoded UTF-8 content of a `SKILL.md` file.

    Returns:
        Frozen ParsedEntrypoint containing parsed data, normalized profile, or error
        details without raising on malformed user content.
    """
    try:
        frontmatter = parse_frontmatter(text)
    except FrontmatterError as exc:
        return ParsedEntrypoint(
            text=text,
            data=None,
            profile=None,
            profile_error=None,
            body=None,
            body_offset=len(text),
            error=str(exc),
        )
    if frontmatter.data is None:
        return ParsedEntrypoint(
            text=text,
            data=None,
            profile=None,
            profile_error=None,
            body=frontmatter.body,
            body_offset=frontmatter.body_offset,
            error="frontmatter must start with '---'",
        )

    profile: SkillMetadata | None = None
    profile_error: str | None = None
    try:
        profile = normalize_skill_metadata(frontmatter.data)
    except SkillMetadataError as exc:
        profile_error = str(exc)

    return ParsedEntrypoint(
        text=text,
        data=frontmatter.data,
        profile=profile,
        profile_error=profile_error,
        body=frontmatter.body,
        body_offset=frontmatter.body_offset,
        error=None,
    )


def parse_entrypoint(
    path: Path,
    *,
    root: Path | None = None,
) -> ParsedEntrypoint | None:
    """Read and parse a contained `SKILL.md` file, returning None if unreadable.

    Args:
        path: Path to the `SKILL.md` file to inspect.
        root: Optional enclosing directory boundary; defaults to the file's parent.

    Returns:
        ParsedEntrypoint when the file is contained and readable UTF-8, else None.
    """
    boundary = root if root is not None else path.parent
    try:
        text = read_utf8_text(path, root=boundary)
    except (FileBoundaryError, FileReadError):
        return None
    return parse_entrypoint_text(text)
