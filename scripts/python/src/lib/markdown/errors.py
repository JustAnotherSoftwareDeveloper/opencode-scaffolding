"""Domain exceptions for Markdown and YAML frontmatter parsing."""

from __future__ import annotations

from lib.errors import OpenCodeScriptError


class FrontmatterError(OpenCodeScriptError):
    """Raised when Markdown YAML frontmatter is malformed or exceeds safety limits.

    Attributes:
        reason: Concise explanation of why frontmatter parsing failed.
        line: Optional 1-based line number associated with the failure.
    """

    def __init__(self, reason: str, *, line: int | None = None) -> None:
        """Initialize a frontmatter parsing error.

        Args:
            reason: Human-readable explanation of the frontmatter defect.
            line: Optional 1-based line number where the defect occurred.
        """
        super().__init__(reason)
        self.reason = reason
        self.line = line
