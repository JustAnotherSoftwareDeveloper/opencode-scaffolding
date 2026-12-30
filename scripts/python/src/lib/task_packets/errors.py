"""Domain exceptions for canonical task-packet operations."""

from __future__ import annotations

from lib.errors import OpenCodeScriptError


class TaskPacketError(OpenCodeScriptError):
    """Base error for canonical task-packet capability failures."""


class InvalidTaskPacketError(TaskPacketError):
    """Raised when a packet fails canonical task-packet schema validation."""


class TaskPacketSchemaError(TaskPacketError):
    """Raised when the canonical task-packet schema cannot be loaded or compiled."""


class RenderValidationError(TaskPacketError):
    """Raised when task Markdown rendering input or output path is invalid."""
