"""Bounded segment-aware glob path matching for predecessor-read checks."""

from __future__ import annotations

import fnmatch
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence


def _normalize_glob_path(raw: str) -> str:
    cleaned = raw.strip().strip("`").replace("\\", "/")
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return cleaned


def _segments_match(
    pat_parts: Sequence[str],
    cand_parts: Sequence[str],
) -> bool:
    cand_len = len(cand_parts)
    # dp[j] tracks whether pat_parts[:i] matches cand_parts[:j] without backtracking.
    dp = [False] * (cand_len + 1)
    dp[0] = True
    for pat_seg in pat_parts:
        next_dp = [False] * (cand_len + 1)
        if pat_seg == "**":
            seen_true = False
            for j in range(cand_len + 1):
                if dp[j]:
                    seen_true = True
                next_dp[j] = seen_true
        else:
            for j in range(1, cand_len + 1):
                if dp[j - 1] and fnmatch.fnmatchcase(cand_parts[j - 1], pat_seg):
                    next_dp[j] = True
        dp = next_dp
    return dp[cand_len]


def bounded_path_matches(pattern: str, candidate: str) -> bool:
    """Return whether candidate matches literal or glob pattern with segment semantics.

    Supports literal equality, single-segment globs (`*`, `?`, `[...]`), and
    recursive `**` wildcards that match zero or more path segments while preserving
    suffix matching (for example, `src/**/*.py` matches `src/a/b.py` and `src/b.py`
    while rejecting `src/README.md`).

    Args:
        pattern: Literal path or glob pattern.
        candidate: Candidate workspace-relative path to test.

    Returns:
        True when candidate matches pattern, False otherwise.
    """
    pat = _normalize_glob_path(pattern)
    cand = _normalize_glob_path(candidate)
    if not pat or not cand:
        return False
    if not any(ch in pat for ch in "*?["):
        return cand == pat
    return _segments_match(pat.split("/"), cand.split("/"))
