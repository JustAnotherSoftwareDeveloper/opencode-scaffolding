"""Domain exceptions for safe filesystem operations and path containment."""

from __future__ import annotations

from typing import TYPE_CHECKING

from lib.errors import OpenCodeScriptError

if TYPE_CHECKING:
    from pathlib import Path


class FsError(OpenCodeScriptError):
    """Base error for filesystem containment and I/O failures."""


class FileBoundaryError(FsError):
    """Raised when a path escapes its permitted root directory.

    Attributes:
        path: Candidate path that violated the boundary.
        root: Permitted root directory that rejected the path.
    """

    def __init__(self, path: Path, root: Path) -> None:
        """Initialize a path boundary violation error.

        Args:
            path: Candidate path that escaped the permitted root.
            root: Root directory boundary that was violated.
        """
        super().__init__(f"Path {path} escapes root {root}")
        self.path = path
        self.root = root


class FileReadError(FsError):
    """Raised when a file cannot be validated or read safely.

    Attributes:
        path: File path that failed validation or reading.
        reason: Human-readable explanation of the read failure.
    """

    def __init__(self, path: Path, reason: str) -> None:
        """Initialize a file read error.

        Args:
            path: Target path that could not be read.
            reason: Concise explanation of why the read failed.
        """
        super().__init__(f"Failed to read {path}: {reason}")
        self.path = path
        self.reason = reason
