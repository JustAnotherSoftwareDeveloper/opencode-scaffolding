"""Pure Markdown ATX heading, section-body, and inline-code extraction."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from .masking import LineIndex, iter_inline_code_spans, prose_text
from .models import InlineCodeSpan, MarkdownHeading

if TYPE_CHECKING:
    from collections.abc import Iterator

_ATX_HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$", re.MULTILINE)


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
