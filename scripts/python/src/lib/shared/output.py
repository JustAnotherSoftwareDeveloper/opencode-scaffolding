"""Deterministic JSON and text output formatting helpers."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any


def format_json(
    data: object,
    *,
    indent: int = 2,
    sort_keys: bool = False,
    default: Any = str,
) -> str:
    """Serialize *data* as a formatted JSON string with a trailing newline."""
    return (
        json.dumps(data, indent=indent, sort_keys=sort_keys, default=default)
        + "\n"
    )


def format_text_result(
    data: Mapping[str, object],
    *,
    separator: str = ": ",
) -> str:
    """Render a mapping as ``key<separator>value`` lines."""
    lines = [f"{key}{separator}{value}" for key, value in data.items()]
    return "\n".join(lines) + "\n"


def format_error(message: str) -> str:
    """Format a standardized ``Error: ...`` diagnostic line."""
    return f"Error: {message}\n"
