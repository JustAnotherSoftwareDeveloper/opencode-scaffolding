"""Domain constants and exceptions for canonical task-packet operations."""

from __future__ import annotations

MAX_DOCUMENTATION_SKILLS = 3
MAX_TASK_SKILLS = 1 + MAX_DOCUMENTATION_SKILLS


class InvalidTaskPacketError(ValueError):
    """Raised when a packet fails canonical task-packet validation."""


class TaskPacketSchemaError(RuntimeError):
    """Raised when the canonical task-packet schema cannot be loaded."""


class RenderValidationError(ValueError):
    """Raised when task Markdown rendering input or output path is invalid."""
