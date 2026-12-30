"""Linear-time Markdown non-prose masking and line-number indexing."""

from __future__ import annotations

import bisect
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator

_FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_FENCE_CLOSE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*$")
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)


class LineIndex:
    """Precomputed newline offset table mapping character offsets to 1-based lines."""

    def __init__(self, text: str) -> None:
        """Index all newline positions in text for O(log L) line lookups.

        Args:
            text: Source text whose line numbers will be queried.
        """
        self._newlines = [idx for idx, ch in enumerate(text) if ch == "\n"]

    def line_at(self, offset: int) -> int:
        """Compute the 1-based line number for a 0-based character offset.

        Args:
            offset: Zero-based character offset into the indexed text.

        Returns:
            One-based line number containing offset.
        """
        return bisect.bisect_left(self._newlines, offset) + 1


def _blank_preserving_newlines(value: str) -> str:
    return "".join("\n" if ch == "\n" else " " for ch in value)


def mask_fenced_code(text: str) -> str:
    """Blank backtick and tilde fenced code blocks while preserving line numbers.

    Args:
        text: Source Markdown document text.

    Returns:
        Text of identical length and line structure with fenced code blanked out.
    """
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
                output.append(_blank_preserving_newlines(line))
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
        output.append(_blank_preserving_newlines(line))
    return "".join(output)


def mask_html_comments(text: str) -> str:
    """Blank HTML comments while preserving line numbers.

    Args:
        text: Source Markdown document text.

    Returns:
        Text of identical length and line structure with HTML comments blanked out.
    """
    return _HTML_COMMENT.sub(
        lambda match: _blank_preserving_newlines(match.group(0)),
        text,
    )


def iter_inline_code_spans(text: str) -> Iterator[tuple[int, int, str]]:
    """Scan CommonMark-style inline code spans in linear time without backtracking.

    Spans cannot cross a blank line, preventing unclosed backticks from consuming the
    rest of a document.

    Args:
        text: Live Markdown prose (typically already masked for fenced code/comments).

    Yields:
        Tuples of `(start_offset, end_offset, body)` for each matched inline code span.
    """
    length = len(text)
    index = 0
    while index < length:
        if text[index] != "`":
            index += 1
            continue
        tick_end = index
        while tick_end < length and text[tick_end] == "`":
            tick_end += 1
        tick_len = tick_end - index

        # Limit search to the current paragraph so a lone backtick cannot swallow text.
        para_break = re.search(r"\n[ \t]*\n", text[tick_end:])
        search_limit = (
            tick_end + para_break.start() if para_break is not None else length
        )

        cursor = tick_end
        matched_end: int | None = None
        while cursor < search_limit:
            if text[cursor] != "`":
                cursor += 1
                continue
            close_end = cursor
            while close_end < search_limit and text[close_end] == "`":
                close_end += 1
            if close_end - cursor == tick_len and cursor > tick_end:
                matched_end = close_end
                break
            cursor = close_end

        if matched_end is not None:
            body = text[tick_end : matched_end - tick_len]
            yield (index, matched_end, body)
            index = matched_end
        else:
            index = tick_end


def mask_inline_code(text: str) -> str:
    """Blank inline code spans in linear time while preserving line numbers.

    Args:
        text: Source Markdown text.

    Returns:
        Text of identical length and line structure with inline code blanked out.
    """
    spans = list(iter_inline_code_spans(text))
    if not spans:
        return text
    parts: list[str] = []
    last = 0
    for start, end, _ in spans:
        parts.append(text[last:start])
        parts.append(_blank_preserving_newlines(text[start:end]))
        last = end
    parts.append(text[last:])
    return "".join(parts)


def prose_text(text: str) -> str:
    """Mask fenced code blocks and HTML comments while leaving inline code intact.

    Args:
        text: Source Markdown text.

    Returns:
        Live prose text with line numbers preserved.
    """
    return mask_html_comments(mask_fenced_code(text))
