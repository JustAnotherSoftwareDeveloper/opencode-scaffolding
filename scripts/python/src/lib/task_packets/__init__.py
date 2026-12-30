"""Canonical task-packet schema loading, validation, autofix, init, and rendering.

Exports domain errors (TaskPacketError, InvalidTaskPacketError, TaskPacketSchemaError,
RenderValidationError); immutable models and constants (MAX_DOCUMENTATION_SKILLS,
MAX_TASK_SKILLS, DiagnosticLevel, TaskCriterion, TaskDiagnostic, AutoFixResult);
schema loaders (default_repo_root, load_task_packet_schema); validators
(root_schema_errors, format_root_errors, validate_root, validate,
validate_task_graph); skills-only autofix (repair_task_skills, auto_fix,
auto_fix_task_structure); and publication and Markdown rendering entry points
(initialize_task_packet, inline_text, render_markdown_text, render_task_markdown).
"""

from __future__ import annotations

from .autofix import auto_fix as auto_fix
from .autofix import auto_fix_task_structure as auto_fix_task_structure
from .autofix import repair_task_skills as repair_task_skills
from .dag import validate_task_graph as validate_task_graph
from .errors import InvalidTaskPacketError as InvalidTaskPacketError
from .errors import RenderValidationError as RenderValidationError
from .errors import TaskPacketError as TaskPacketError
from .errors import TaskPacketSchemaError as TaskPacketSchemaError
from .initialize import initialize_task_packet as initialize_task_packet
from .models import MAX_DOCUMENTATION_SKILLS as MAX_DOCUMENTATION_SKILLS
from .models import MAX_TASK_SKILLS as MAX_TASK_SKILLS
from .models import AutoFixResult as AutoFixResult
from .models import DiagnosticLevel as DiagnosticLevel
from .models import TaskCriterion as TaskCriterion
from .models import TaskDiagnostic as TaskDiagnostic
from .render import inline_text as inline_text
from .render import render_markdown_text as render_markdown_text
from .render import render_task_markdown as render_task_markdown
from .schema import default_repo_root as default_repo_root
from .schema import load_task_packet_schema as load_task_packet_schema
from .validate import format_root_errors as format_root_errors
from .validate import root_schema_errors as root_schema_errors
from .validate import validate as validate
from .validate import validate_root as validate_root

__all__ = [
    "MAX_DOCUMENTATION_SKILLS",
    "MAX_TASK_SKILLS",
    "AutoFixResult",
    "DiagnosticLevel",
    "InvalidTaskPacketError",
    "RenderValidationError",
    "TaskCriterion",
    "TaskDiagnostic",
    "TaskPacketError",
    "TaskPacketSchemaError",
    "auto_fix",
    "auto_fix_task_structure",
    "default_repo_root",
    "format_root_errors",
    "initialize_task_packet",
    "inline_text",
    "load_task_packet_schema",
    "render_markdown_text",
    "render_task_markdown",
    "repair_task_skills",
    "root_schema_errors",
    "validate",
    "validate_root",
    "validate_task_graph",
]
