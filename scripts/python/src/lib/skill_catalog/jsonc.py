"""Single-pass JSONC stripper and strict JSON object parser."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Final

from pydantic import TypeAdapter

from .errors import ConfigSourceError

if TYPE_CHECKING:
    from pathlib import Path

_WHITESPACE_CHARS: Final[frozenset[str]] = frozenset(" \t\r\n")
_JSON_OBJECT_ADAPTER: Final[TypeAdapter[dict[str, object]]] = TypeAdapter(
    dict[str, object]
)


def _consume_string(text: str, start: int) -> tuple[str, int]:
    """Consume a double-quoted JSON string literal while preserving escapes.

    Returns:
        Pair of the consumed literal slice and the next scan index.
    """
    idx = start + 1
    length = len(text)
    while idx < length:
        char = text[idx]
        if char == "\\" and idx + 1 < length:
            idx += 2
            continue
        idx += 1
        if char == '"':
            break
    return text[start:idx], idx


def _consume_slash(text: str, idx: int) -> tuple[str, int]:
    """Strip a `//` or `/* ... */` comment starting at idx, or keep `/`.

    Returns:
        Pair of the replacement text preserving line breaks and the next scan index.

    Raises:
        ValueError: If a block comment is unterminated.
    """
    if idx + 1 >= len(text):
        return "/", idx + 1
    nxt = text[idx + 1]
    if nxt == "/":
        idx += 2
        while idx < len(text) and text[idx] not in ("\n", "\r"):
            idx += 1
        return "", idx
    if nxt == "*":
        end = text.find("*/", idx + 2)
        if end == -1:
            raise ValueError("unterminated block comment")
        # Preserve exact newline count so json.loads reports accurate line numbers;
        # emit a single space on single-line comments to separate adjacent tokens.
        newlines = text[idx + 2 : end].count("\n")
        return ("\n" * newlines if newlines else " "), end + 2
    return "/", idx + 1


def strip_jsonc(text: str) -> str:
    """Convert JSONC text with comments and trailing commas into strict JSON.

    Performs comment stripping and trailing-comma removal in a single O(N) pass while
    preserving line breaks so downstream `json.loads` errors report accurate lines.
    Propagates ValueError if text contains an unterminated block comment.

    Args:
        text: Raw JSON or JSONC document text.

    Returns:
        Strict JSON string with comments and trailing commas removed.
    """
    out: list[str] = []
    idx = 0
    length = len(text)
    # Track the output slot of a candidate trailing comma so comments or whitespace
    # between a comma and a closing delimiter resolve without a second pass.
    pending_comma_idx: int | None = None
    # Prevent stripping invalid leading commas immediately after `{` or `[`.
    after_opener = False

    while idx < length:
        char = text[idx]
        if char == '"':
            token, idx = _consume_string(text, idx)
            out.append(token)
            pending_comma_idx = None
            after_opener = False
        elif char in _WHITESPACE_CHARS:
            out.append(char)
            idx += 1
        elif char == "/":
            token, idx = _consume_slash(text, idx)
            if token:
                out.append(token)
        elif char == ",":
            out.append(char)
            # Leave leading or consecutive commas intact so json.loads rejects them.
            pending_comma_idx = (
                len(out) - 1 if not after_opener and pending_comma_idx is None else None
            )
            idx += 1
        elif char in ("}", "]"):
            if pending_comma_idx is not None:
                out[pending_comma_idx] = ""
                pending_comma_idx = None
            after_opener = False
            out.append(char)
            idx += 1
        else:
            pending_comma_idx = None
            after_opener = char in ("{", "[")
            out.append(char)
            idx += 1

    return "".join(out)


def parse_jsonc(text: str, *, config_path: Path) -> dict[str, object]:
    """Parse one JSON or JSONC config file into a top-level string-keyed mapping.

    Args:
        text: Raw JSON or JSONC text read from config_path.
        config_path: Config file path attached to raised ConfigSourceError messages.

    Returns:
        Top-level JSON object dictionary.

    Raises:
        ConfigSourceError: If text is malformed JSONC or does not decode to a mapping.
    """
    try:
        parsed: object = json.loads(strip_jsonc(text))
    except ValueError as exc:
        raise ConfigSourceError(config_path, f"malformed JSONC: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ConfigSourceError(
            config_path,
            f"root must be a JSON object (got {type(parsed).__name__})",
        )
    return _JSON_OBJECT_ADAPTER.validate_python(parsed)
