"""Pure Markdown heading, section, inline-code, and link fact extraction."""

from __future__ import annotations

import bisect
import posixpath
import re
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import unquote

from .masking import LineIndex, iter_inline_code_spans, mask_inline_code, prose_text
from .models import (
    IgnoredTargetReason,
    InlineCodeSpan,
    LinkForm,
    LinkTarget,
    MarkdownHeading,
    ReferenceDefinition,
)

if TYPE_CHECKING:
    from collections.abc import Iterator

_URI_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
_ATX_HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$", re.MULTILINE)
_INLINE_LINK_START = re.compile(r"(?<!\\)(!?)\[([^\]]*)\]\(")
_FULL_REFERENCE = re.compile(r"(?<!\\)(!?)\[([^\]]*)\]\[([^\]]*)\]")
_SHORTCUT_REFERENCE = re.compile(r"(?<!\\)(!?)\[([^\]]+)\]")
_REFERENCE_DEFINITION = re.compile(
    r"^ {0,3}\[([^\]]+)\]:[ \t]*(<[^>]*>|\S+)(?:[ \t]+.*)?$",
    re.MULTILINE,
)
_IMAGE_SUFFIXES = frozenset(
    {
        ".avif",
        ".bmp",
        ".gif",
        ".ico",
        ".jpeg",
        ".jpg",
        ".png",
        ".svg",
        ".tif",
        ".tiff",
        ".webp",
    }
)


def normalize_link_label(label: str) -> str:
    """Normalize a Markdown reference label via whitespace collapse and case-folding.

    Args:
        label: Raw reference label inside brackets.

    Returns:
        Normalized comparison key matching CommonMark label equivalence.
    """
    return " ".join(label.split()).casefold()


def _clean_destination(raw: str) -> str:
    value = raw.strip()
    if not value:
        return ""
    if value.startswith("<"):
        closing = value.find(">")
        if closing < 0:
            return ""
        return value[1:closing].strip()
    return value.split()[0]


def _unwrap_definition_target(raw: str) -> str:
    value = raw.strip()
    if value.startswith("<") and value.endswith(">"):
        return value[1:-1].strip()
    return value


def _scan_inline_links(live: str) -> Iterator[tuple[int, int, int, bool, str]]:
    # Supports one level of balanced parentheses in inline Markdown link destinations.
    length = len(live)
    for match in _INLINE_LINK_START.finditer(live):
        dest_start = match.end()
        cursor = dest_start
        depth = 1
        in_angle = cursor < length and live[cursor] == "<"
        while cursor < length and depth > 0:
            ch = live[cursor]
            if ch == "\n":
                break
            if in_angle:
                if ch == ">":
                    in_angle = False
                cursor += 1
                continue
            if ch == "\\" and cursor + 1 < length:
                cursor += 2
                continue
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    break
            cursor += 1
        if depth != 0:
            continue
        raw_dest = live[dest_start:cursor]
        destination = _clean_destination(raw_dest)
        yield (match.start(), cursor + 1, dest_start, bool(match.group(1)), destination)


def _iter_reference_definitions(
    live: str,
    line_index: LineIndex,
) -> Iterator[ReferenceDefinition]:
    for match in _REFERENCE_DEFINITION.finditer(live):
        label = match.group(1)
        # Skip Markdown footnote definitions (`[^note]: ...`), which are not links.
        if label.startswith("^"):
            continue
        destination = _unwrap_definition_target(match.group(2))
        if not destination:
            continue
        yield ReferenceDefinition(
            line=line_index.line_at(match.start(2)),
            label=normalize_link_label(label),
            target=destination,
        )


def _overlaps_sorted(intervals: list[tuple[int, int]], start: int) -> bool:
    idx = bisect.bisect_right(intervals, (start, float("inf"))) - 1
    if idx < 0:
        return False
    earlier_start, earlier_end = intervals[idx]
    return earlier_start <= start < earlier_end


def extract_headings(
    text: str,
    *,
    level: int | None = None,
) -> tuple[MarkdownHeading, ...]:
    """Extract ATX headings from live Markdown prose outside fenced code and comments.

    Args:
        text: Source Markdown document text.
        level: Optional heading depth filter (1 through 6). When None, returns all
            heading levels.

    Returns:
        Tuple of MarkdownHeading records in document order.
    """
    live = prose_text(text)
    line_index = LineIndex(live)
    headings: list[MarkdownHeading] = []
    for match in _ATX_HEADING.finditer(live):
        heading_level = len(match.group(1))
        if level is not None and heading_level != level:
            continue
        headings.append(
            MarkdownHeading(
                level=heading_level,
                title=match.group(2).strip(),
                line=line_index.line_at(match.start()),
                start_offset=match.start(),
                end_offset=match.end(),
            )
        )
    return tuple(headings)


def extract_section_body(
    text: str,
    heading_title: str,
    *,
    level: int = 2,
) -> str | None:
    """Extract the raw body slice under a named ATX heading, ignoring fenced code.

    Args:
        text: Source Markdown document text.
        heading_title: Exact heading title to locate.
        level: ATX heading level to match (defaults to 2 for `##`).

    Returns:
        Raw section text up to the next heading of the same or higher level, or None
        when no matching heading exists.
    """
    all_headings = extract_headings(text)
    for idx, heading in enumerate(all_headings):
        if heading.level == level and heading.title == heading_title:
            body_start = heading.end_offset
            body_end = len(text)
            for nxt in all_headings[idx + 1 :]:
                if nxt.level <= level:
                    body_end = nxt.start_offset
                    break
            return text[body_start:body_end]
    return None


def iter_inline_code(text: str) -> Iterator[InlineCodeSpan]:
    """Yield inline code spans from live Markdown prose outside fenced code/comments.

    Args:
        text: Source Markdown document text.

    Yields:
        InlineCodeSpan records in document order.
    """
    live = prose_text(text)
    line_index = LineIndex(live)
    for start, _end, body in iter_inline_code_spans(live):
        yield InlineCodeSpan(
            line=line_index.line_at(start),
            text=body,
        )


def iter_link_targets(text: str) -> Iterator[LinkTarget]:
    """Yield live inline links and reference definitions from Markdown prose.

    Fenced code blocks, HTML comments, and inline code spans are excluded. Image links
    are yielded with `is_image=True` so callers decide whether to inspect or skip them.

    Args:
        text: Source Markdown document text.

    Yields:
        LinkTarget records for inline links followed by reference definitions.
    """
    live = mask_inline_code(prose_text(text))
    line_index = LineIndex(live)
    for _start, _end, dest_start, is_image, destination in _scan_inline_links(live):
        if not destination:
            continue
        yield LinkTarget(
            line=line_index.line_at(dest_start),
            target=destination,
            is_image=is_image,
            form=LinkForm.INLINE,
        )
    for definition in _iter_reference_definitions(live, line_index):
        yield LinkTarget(
            line=definition.line,
            target=definition.target,
            is_image=False,
            form=LinkForm.DEFINITION,
        )


def iter_route_links(text: str) -> Iterator[LinkTarget]:
    """Yield live non-image link usages that establish disclosure routes.

    Bare reference definitions declare targets for link-closure checks but do not
    themselves constitute a prose route edge.

    Args:
        text: Source Markdown document text.

    Yields:
        LinkTarget records for inline, full/collapsed reference, and shortcut links.
    """
    live = mask_inline_code(prose_text(text))
    line_index = LineIndex(live)
    definitions: dict[str, str] = {}
    for definition in _iter_reference_definitions(live, line_index):
        definitions.setdefault(definition.label, definition.target)

    occupied: list[tuple[int, int]] = []
    for start, end, dest_start, is_image, destination in _scan_inline_links(live):
        occupied.append((start, end))
        if is_image or not destination:
            continue
        yield LinkTarget(
            line=line_index.line_at(dest_start),
            target=destination,
            is_image=False,
            form=LinkForm.INLINE,
        )

    for match in _FULL_REFERENCE.finditer(live):
        occupied.append(match.span())
        if match.group(1):
            continue
        label = match.group(3) or match.group(2)
        target = definitions.get(normalize_link_label(label))
        if target is None:
            continue
        yield LinkTarget(
            line=line_index.line_at(match.start()),
            target=target,
            is_image=False,
            form=LinkForm.REFERENCE,
        )

    occupied.sort()
    for match in _SHORTCUT_REFERENCE.finditer(live):
        if match.group(1):
            continue
        start, end = match.span()
        if _overlaps_sorted(occupied, start):
            continue
        # Reject brackets followed by `[`, `(`, or `:` (full links or definitions).
        tail = live[end:]
        if tail.startswith(("[", "(")) or re.match(r"[ \t]*:", tail):
            continue
        target = definitions.get(normalize_link_label(match.group(2)))
        if target is None:
            continue
        yield LinkTarget(
            line=line_index.line_at(start),
            target=target,
            is_image=False,
            form=LinkForm.SHORTCUT,
        )


def ignored_target_reason(raw: str) -> IgnoredTargetReason | None:
    """Classify why a link target is not a local file path, or return None if it is.

    Args:
        raw: Raw link destination string.

    Returns:
        IgnoredTargetReason when the target is empty, fragment-only, a URI, absolute,
        or an image file; None when it points to a local non-image relative file.
    """
    value = raw.strip()
    if not value:
        return IgnoredTargetReason.EMPTY
    if value.startswith("#"):
        return IgnoredTargetReason.FRAGMENT
    if _URI_SCHEME.match(value):
        return IgnoredTargetReason.URI
    if value.startswith(("/", "\\", "~")):
        return IgnoredTargetReason.ABSOLUTE
    path_part = value.split("#", 1)[0].split("?", 1)[0]
    if not path_part:
        return IgnoredTargetReason.FRAGMENT
    if Path(path_part).suffix.lower() in _IMAGE_SUFFIXES:
        return IgnoredTargetReason.IMAGE
    return None


def local_relative_path(raw: str) -> Path | None:
    """Decode a local relative link target into a Path, or return None if ignored.

    Args:
        raw: Raw link destination string.

    Returns:
        URL-decoded relative Path for local non-image targets, or None when ignored or
        containing NUL bytes.
    """
    if ignored_target_reason(raw) is not None:
        return None
    value = raw.strip()
    path_part = value.split("#", 1)[0].split("?", 1)[0]
    decoded = unquote(path_part)
    if not decoded or "\x00" in decoded:
        return None
    return Path(decoded)


def normalize_relative_link(raw: str) -> str | None:
    """Normalize a local Markdown link relative to a workspace directory.

    Three-way return convention:
    - Returns None for external URIs, `mailto:`, empty links, and fragment-only links.
    - Returns `""` (empty string) when a link attempts unsafe absolute or `..` escape.
    - Returns the normalized POSIX relative path for safe internal links.

    Args:
        raw: Raw link target string.

    Returns:
        Normalized POSIX relative path, `""` on unsafe escape, or None when ignored.
    """
    target = raw.strip().split("#", 1)[0].split("?", 1)[0].strip()
    if not target or _URI_SCHEME.match(target):
        return None
    if target.startswith(("/", "\\")):
        return ""
    norm = posixpath.normpath(target.replace("\\", "/"))
    if norm in {"", "."} or norm == ".." or norm.startswith("../"):
        return ""
    return norm
