"""Git repository root discovery helpers."""

from __future__ import annotations

from pathlib import Path


def find_git_root(start: Path | None = None) -> Path | None:
    """Walk up from *start* to find the nearest directory containing .git."""
    current = (start or Path.cwd()).resolve()
    for ancestor in [current, *current.parents]:
        if (ancestor / ".git").is_dir():
            return ancestor
    return None
