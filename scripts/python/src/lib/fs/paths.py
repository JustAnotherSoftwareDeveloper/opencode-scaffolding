"""Path containment and deterministic relative display helpers."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .errors import FileBoundaryError, FileReadError

if TYPE_CHECKING:
    from pathlib import Path


def resolve_path(path: Path) -> Path:
    """Resolve a path to its canonical absolute form or raise FileReadError.

    Args:
        path: File or directory path to resolve.

    Returns:
        Resolved canonical path.

    Raises:
        FileReadError: If resolution fails due to an OS error or symlink cycle.
    """
    try:
        # CPython 3.12 raises RuntimeError (not OSError) on ELOOP symlink cycles.
        return path.resolve()
    except (OSError, RuntimeError) as exc:
        raise FileReadError(path, str(exc)) from exc


def is_within(candidate: Path, root: Path) -> bool:
    """Check whether a resolved candidate path stays inside a resolved root.

    Args:
        candidate: File or directory path to verify.
        root: Enclosing directory boundary.

    Returns:
        True when both paths resolve cleanly and candidate is inside or equal to root;
        False on escape or unresolvable symlink cycles.
    """
    try:
        # CPython 3.12 raises RuntimeError (not OSError) on ELOOP symlink cycles.
        resolved_root = root.resolve()
        resolved_candidate = candidate.resolve()
    except (OSError, RuntimeError):
        return False
    return resolved_candidate.is_relative_to(resolved_root)


def contain_path(root: Path, candidate: Path) -> Path:
    """Resolve a candidate path against a root and reject escapes outside root.

    Args:
        root: Enclosing directory boundary.
        candidate: Absolute path or path relative to root.

    Returns:
        Resolved path guaranteed to reside inside root.

    Raises:
        FileBoundaryError: If candidate resolves outside root or forms a symlink loop.
    """
    try:
        resolved_root = root.resolve()
        joined = candidate if candidate.is_absolute() else resolved_root / candidate
        resolved_candidate = joined.resolve()
    except (OSError, RuntimeError) as exc:
        raise FileBoundaryError(candidate, root) from exc
    if not resolved_candidate.is_relative_to(resolved_root):
        raise FileBoundaryError(candidate, root)
    return resolved_candidate


def display_relative(path: Path, root: Path) -> str:
    """Format a path relative to root using POSIX separators when contained.

    Args:
        path: Path to format for diagnostics or reports.
        root: Preferred base directory for relative display.

    Returns:
        POSIX relative path inside root, or the full POSIX path if outside root.
    """
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except (OSError, RuntimeError, ValueError):
        return path.as_posix()
