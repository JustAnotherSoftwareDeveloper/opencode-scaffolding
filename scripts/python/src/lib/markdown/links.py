"""Pure Markdown inline, reference, and shortcut link extraction."""

from __future__ import annotations

import bisect
import re
from typing import TYPE_CHECKING

from .masking import LineIndex, mask_inline_code, prose_text
from .models import LinkForm, LinkTarget, ReferenceDefinition

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

_INLINE_LINK_START = re.compile(r"(?<!\\)(!?)\[([^\]]*)\]\(")
_FULL_REFERENCE = re.compile(r"(?<!\\)(!?)\[([^\]]*)\]\[([^\]]*)\]")
_SHORTCUT_REFERENCE = re.compile(r"(?<!\\)(!?)\[([^\]]+)\]")
_REFERENCE_DEFINITION = re.compile(
    r"^ {0,3}\[([^\]]+)\]:[ \t]*(<[^>]*>|\S+)(?:[ \t]+.*)?$",
    re.MULTILINE,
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


def _find_inline_link_end(live: str, dest_start: int) -> int | None:
    # Tracks balanced parentheses and angle-bracketed destinations on one line.
    length = len(live)
    cursor = dest_start
    depth = 1
    in_angle = cursor < length and live[cursor] == "<"
    while cursor < length:
        ch = live[cursor]
        if ch == "\n":
            return None
        if in_angle:
            in_angle = ch != ">"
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
                return cursor
        cursor += 1
    return None


def _scan_inline_links(live: str) -> Iterator[tuple[int, int, int, bool, str]]:
    for match in _INLINE_LINK_START.finditer(live):
        dest_start = match.end()
        dest_end = _find_inline_link_end(live, dest_start)
        if dest_end is None:
            continue
        destination = _clean_destination(live[dest_start:dest_end])
        yield (
            match.start(),
            dest_end + 1,
            dest_start,
            bool(match.group(1)),
            destination,
        )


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


def _iter_inline_route_links(
    live: str,
    line_index: LineIndex,
    occupied: list[tuple[int, int]],
) -> Iterator[LinkTarget]:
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


def _iter_reference_route_links(
    live: str,
    line_index: LineIndex,
    definitions: Mapping[str, str],
    occupied: list[tuple[int, int]],
) -> Iterator[LinkTarget]:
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


def _iter_shortcut_route_links(
    live: str,
    line_index: LineIndex,
    definitions: Mapping[str, str],
    occupied: list[tuple[int, int]],
) -> Iterator[LinkTarget]:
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
    yield from _iter_inline_route_links(live, line_index, occupied)
    yield from _iter_reference_route_links(live, line_index, definitions, occupied)
    occupied.sort()
    yield from _iter_shortcut_route_links(live, line_index, definitions, occupied)
