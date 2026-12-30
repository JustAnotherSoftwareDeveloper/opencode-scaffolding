"""Single-pass JSONC stripper and strict JSON object parser."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, cast

from .errors import ConfigSourceError

if TYPE_CHECKING:
    from pathlib import Path

_WHITESPACE_CHARS = frozenset(" \t\r\n")


def strip_jsonc(text: str) -> str:
    """Convert JSONC text with comments and trailing commas into strict JSON.

    Performs comment stripping and trailing-comma removal in a single O(N) pass while
    preserving line breaks so downstream `json.loads` errors report accurate lines.

    Args:
        text: Raw JSON or JSONC document text.

    Returns:
        Strict JSON string with comments and trailing commas removed.

    Raises:
        ValueError: If text contains an unterminated block comment.
    """
    out: list[str] = []
    idx = 0
    length = len(text)
    in_string = False
    # Track the output slot of a candidate trailing comma so comments or whitespace
    # between a comma and a closing delimiter can be resolved without a second pass.
    pending_comma_idx: int | None = None
    # Prevent stripping invalid leading commas immediately after `{` or `[`.
    after_opener = False

    while idx < length:
        char = text[idx]
        if in_string:
            out.append(char)
            if char == "\\" and idx + 1 < length:
                idx += 1
                out.append(text[idx])
            elif char == '"':
                in_string = False
            idx += 1
            continue

        if char == '"':
            in_string = True
            pending_comma_idx = None
            after_opener = False
            out.append(char)
            idx += 1
            continue

        if char in _WHITESPACE_CHARS:
            out.append(char)
            idx += 1
            continue

        if char == "/" and idx + 1 < length:
            nxt = text[idx + 1]
            if nxt == "/":
                idx += 2
                while idx < length and text[idx] not in ("\n", "\r"):
                    idx += 1
                continue
            if nxt == "*":
                end = text.find("*/", idx + 2)
                if end == -1:
                    raise ValueError("unterminated block comment")
                # Preserve exact newline count so json.loads reports accurate line
                # numbers; emit a single space on single-line comments to separate
                # adjacent tokens.
                newlines = text[idx + 2 : end].count("\n")
                out.append("\n" * newlines if newlines else " ")
                idx = end + 2
                continue

        if char == ",":
            out.append(char)
            if not after_opener and pending_comma_idx is None:
                pending_comma_idx = len(out) - 1
            else:
                # Leave leading or consecutive commas intact so json.loads rejects them.
                pending_comma_idx = None
            idx += 1
            continue

        if char in ("}", "]"):
            if pending_comma_idx is not None:
                out[pending_comma_idx] = ""
                pending_comma_idx = None
            after_opener = False
            out.append(char)
            idx += 1
            continue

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
    return cast("dict[str, object]", parsed)
