"""Canonical task-packet initialization, validation, autofix, and rendering."""

from __future__ import annotations

from .autofix import auto_fix, auto_fix_task_structure
from .initialize import initialize_task_packet
from .models import (
    InvalidTaskPacketError,
    RenderValidationError,
    TaskPacketSchemaError,
)
from .render import inline_text, render_markdown_text, render_task_markdown
from .validate import (
    format_root_errors,
    root_schema_errors,
    validate,
    validate_root,
)

__all__ = [
    "InvalidTaskPacketError",
    "RenderValidationError",
    "TaskPacketSchemaError",
    "auto_fix",
    "auto_fix_task_structure",
    "format_root_errors",
    "initialize_task_packet",
    "inline_text",
    "render_markdown_text",
    "render_task_markdown",
    "root_schema_errors",
    "validate",
    "validate_root",
]
