"""Private Markdown fact extraction for the canonical skill rules.

This module owns the link, reference-definition, and inline-code grammar used
by the canonical checks. It produces private parsed facts only; no shared
serialized AST is created.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

_URI_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
_FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_FENCE_CLOSE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*$")
_INLINE_LINK = re.compile(r"(?<!\\)(!?)\[([^\]]*)\]\(([^)]*)\)")
_FULL_REFERENCE = re.compile(r"(?<!\\)(!?)\[([^\]]*)\]\[([^\]]*)\]")
_SHORTCUT_REFERENCE = re.compile(r"(?<!\\)(!?)\[([^\]]+)\]")
_REFERENCE_DEFINITION = re.compile(
    r"^ {0,3}\[([^\]]+)\]:[ \t]*(<[^>]*>|\S+)(?:[ \t]+.*)?$",
    re.MULTILINE,
)
_INLINE_CODE = re.compile(
    r"(?P<ticks>`+)(?P<body>(?:(?!\n[ \t]*\n).)+?)(?P=ticks)",
    re.DOTALL,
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


@dataclass(frozen=True)
class LinkTarget:
    """One live link target with its source line and form."""

    line: int
    target: str
    is_image: bool
    form: str


@dataclass(frozen=True)
class InlineCodeSpan:
    """One inline code span with its source line and content."""

    line: int
    text: str


@dataclass(frozen=True)
class ReferenceDefinition:
    """One declared Markdown reference definition."""

    line: int
    label: str
    target: str


def _blank(value: str) -> str:
    """Replace non-newline characters with spaces to preserve line numbers."""
    return "".join("\n" if character == "\n" else " " for character in value)


def _line_number(text: str, offset: int) -> int:
    """Return the one-based line number of *offset* in *text*."""
    return text.count("\n", 0, offset) + 1


def mask_fenced_code(text: str) -> str:
    """Blank fenced code blocks while preserving line numbering."""
    lines = text.splitlines(keepends=True)
    output: list[str] = []
    fence: tuple[str, int] | None = None
    for line in lines:
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)
        if fence is None:
            opening = _FENCE_OPEN.match(line)
            if indent <= 3 and opening is not None:
                marker = opening.group(1)
                fence = (marker[0], len(marker))
                output.append(_blank(line))
            else:
                output.append(line)
            continue
        closing = _FENCE_CLOSE.match(line)
        if (
            indent <= 3
            and closing is not None
            and closing.group(1)[0] == fence[0]
            and len(closing.group(1)) >= fence[1]
        ):
            fence = None
        output.append(_blank(line))
    return "".join(output)


def mask_html_comments(text: str) -> str:
    """Blank HTML comments while preserving line numbering."""
    return re.sub(
        r"<!--.*?-->",
        lambda match: _blank(match.group(0)),
        text,
        flags=re.DOTALL,
    )


def mask_inline_code(text: str) -> str:
    """Blank inline code spans while preserving line numbering."""
    return _INLINE_CODE.sub(
        lambda match: _blank(match.group(0)),
        text,
    )


def prose_text(text: str) -> str:
    """Return live prose with fenced code and HTML comments blanked."""
    return mask_html_comments(mask_fenced_code(text))


def _clean_destination(raw: str) -> str:
    """Return the destination from a parenthesized link payload."""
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
    """Return the destination from a reference-definition target."""
    value = raw.strip()
    if value.startswith("<") and value.endswith(">"):
        return value[1:-1].strip()
    return value


def _normalize_label(label: str) -> str:
    """Normalize a reference label the way Markdown matches one."""
    return " ".join(label.split()).casefold()


def _reference_definitions(live: str) -> Iterator[ReferenceDefinition]:
    """Yield declared reference definitions from live prose."""
    for match in _REFERENCE_DEFINITION.finditer(live):
        label = match.group(1)
        if label.startswith("^"):
            continue
        destination = _unwrap_definition_target(match.group(2))
        if not destination:
            continue
        yield ReferenceDefinition(
            line=_line_number(live, match.start(2)),
            label=_normalize_label(label),
            target=destination,
        )


def iter_link_targets(text: str) -> Iterator[LinkTarget]:
    """Yield live inline links and reference definitions.

    Images are yielded with ``is_image`` true so callers can ignore them.
    Fenced code, HTML comments, and inline code are not live prose.
    """
    live = mask_inline_code(prose_text(text))
    for match in _INLINE_LINK.finditer(live):
        destination = _clean_destination(match.group(3))
        if not destination:
            continue
        yield LinkTarget(
            line=_line_number(live, match.start(3)),
            target=destination,
            is_image=bool(match.group(1)),
            form="inline",
        )
    for definition in _reference_definitions(live):
        yield LinkTarget(
            line=definition.line,
            target=definition.target,
            is_image=False,
            form="definition",
        )


def iter_route_links(text: str) -> Iterator[LinkTarget]:
    """Yield live non-image link usages suitable for route witnesses.

    A bare reference definition declares a target for LINK-001 closure but is
    not itself a live route edge. Only inline links and text reference-style
    usages count, and image-only uses never create a route.
    """
    live = mask_inline_code(prose_text(text))
    definitions: dict[str, str] = {}
    for definition in _reference_definitions(live):
        definitions.setdefault(definition.label, definition.target)
    occupied: list[tuple[int, int]] = []
    for match in _INLINE_LINK.finditer(live):
        occupied.append(match.span())
        if match.group(1):
            continue
        destination = _clean_destination(match.group(3))
        if not destination:
            continue
        yield LinkTarget(
            line=_line_number(live, match.start(3)),
            target=destination,
            is_image=False,
            form="inline",
        )
    for match in _FULL_REFERENCE.finditer(live):
        occupied.append(match.span())
        if match.group(1):
            continue
        label = match.group(3) or match.group(2)
        target = definitions.get(_normalize_label(label))
        if target is None:
            continue
        yield LinkTarget(
            line=_line_number(live, match.start()),
            target=target,
            is_image=False,
            form="reference",
        )
    for match in _SHORTCUT_REFERENCE.finditer(live):
        if match.group(1):
            continue
        start, end = match.span()
        if any(
            earlier_start <= start < earlier_end
            for earlier_start, earlier_end in occupied
        ):
            continue
        tail = live[end:]
        if tail.startswith(("[", "(")) or re.match(r"[ \t]*:", tail):
            continue
        target = definitions.get(_normalize_label(match.group(2)))
        if target is None:
            continue
        yield LinkTarget(
            line=_line_number(live, start),
            target=target,
            is_image=False,
            form="shortcut",
        )


def iter_inline_code(text: str) -> Iterator[InlineCodeSpan]:
    """Yield inline code spans from live prose."""
    live = prose_text(text)
    for match in _INLINE_CODE.finditer(live):
        yield InlineCodeSpan(
            line=_line_number(live, match.start()),
            text=match.group("body"),
        )


def ignored_target_reason(raw: str) -> str | None:
    """Return why a link target is not a local file, or None when it is.

    URI, absolute, home, fragment-only, and image targets are ignored.
    """
    value = raw.strip()
    if not value:
        return "empty"
    if value.startswith("#"):
        return "fragment"
    if _URI_SCHEME.match(value):
        return "uri"
    if value.startswith(("/", "\\", "~")):
        return "absolute"
    path_part = value.split("#", 1)[0].split("?", 1)[0]
    if not path_part:
        return "fragment"
    if Path(path_part).suffix.lower() in _IMAGE_SUFFIXES:
        return "image"
    return None


def local_relative_path(raw: str) -> Path | None:
    """Return a decoded local relative path, or None for ignored targets."""
    if ignored_target_reason(raw) is not None:
        return None
    value = raw.strip()
    path_part = value.split("#", 1)[0].split("?", 1)[0]
    decoded = unquote(path_part)
    if not decoded or "\x00" in decoded:
        return None
    return Path(decoded)
