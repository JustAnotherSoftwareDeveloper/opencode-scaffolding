"""Canonical task-packet schema loading, validation, autofix, init, and rendering.

Exports domain errors (TaskPacketError, InvalidTaskPacketError, TaskPacketSchemaError,
RenderValidationError); immutable core models and constants (MAX_DOCUMENTATION_SKILLS,
MAX_TASK_SKILLS, DiagnosticLevel, TaskCriterion, ValidationStatus, TaskDiagnostic,
AutoFixResult, ValidationOutcome, PlanningContext, TaskStep, TaskDependency, TaskItem,
TaskPacket); Pydantic v2 boundary DTOs and parsers (PlanningContextModel,
ExecutionStepModel, TaskDependencyModel, TaskItemModel, TaskPacketDocument,
parse_task_packet, parse_task_packet_json, task_packet_to_dict); schema loaders
(PACKAGED_SCHEMA_FILENAME, find_repo_root, default_repo_root, load_task_packet_schema);
validators (root_schema_errors, format_root_errors, validate_root,
validate_post_schema, validate_typed_packet, validate, validate_task_graph,
validate_typed_task_graph); skills-only autofix (repair_task_skills, auto_fix,
auto_fix_task_structure); pure CLI workflow orchestration
(run_validate_task_structure, validate_task_structure_payload); and publication and
Markdown rendering entry points (initialize_task_packet, inline_text,
render_markdown_text, render_task_markdown).
"""

from __future__ import annotations

from .autofix import auto_fix as auto_fix
from .autofix import auto_fix_task_structure as auto_fix_task_structure
from .autofix import repair_task_skills as repair_task_skills
from .dag import validate_task_graph as validate_task_graph
from .dag import validate_typed_task_graph as validate_typed_task_graph
from .dto import ExecutionStepModel as ExecutionStepModel
from .dto import PlanningContextModel as PlanningContextModel
from .dto import TaskDependencyModel as TaskDependencyModel
from .dto import TaskItemModel as TaskItemModel
from .dto import TaskPacketDocument as TaskPacketDocument
from .dto import parse_task_packet as parse_task_packet
from .dto import parse_task_packet_json as parse_task_packet_json
from .dto import task_packet_to_dict as task_packet_to_dict
from .errors import InvalidTaskPacketError as InvalidTaskPacketError
from .errors import RenderValidationError as RenderValidationError
from .errors import TaskPacketError as TaskPacketError
from .errors import TaskPacketSchemaError as TaskPacketSchemaError
from .initialize import initialize_task_packet as initialize_task_packet
from .models import MAX_DOCUMENTATION_SKILLS as MAX_DOCUMENTATION_SKILLS
from .models import MAX_TASK_SKILLS as MAX_TASK_SKILLS
from .models import AutoFixResult as AutoFixResult
from .models import DiagnosticLevel as DiagnosticLevel
from .models import PlanningContext as PlanningContext
from .models import TaskCriterion as TaskCriterion
from .models import TaskDependency as TaskDependency
from .models import TaskDiagnostic as TaskDiagnostic
from .models import TaskItem as TaskItem
from .models import TaskPacket as TaskPacket
from .models import TaskStep as TaskStep
from .models import ValidationOutcome as ValidationOutcome
from .models import ValidationStatus as ValidationStatus
from .render import inline_text as inline_text
from .render import render_markdown_text as render_markdown_text
from .render import render_task_markdown as render_task_markdown
from .schema import PACKAGED_SCHEMA_FILENAME as PACKAGED_SCHEMA_FILENAME
from .schema import default_repo_root as default_repo_root
from .schema import find_repo_root as find_repo_root
from .schema import load_task_packet_schema as load_task_packet_schema
from .validate import format_root_errors as format_root_errors
from .validate import root_schema_errors as root_schema_errors
from .validate import validate as validate
from .validate import validate_post_schema as validate_post_schema
from .validate import validate_root as validate_root
from .validate import validate_typed_packet as validate_typed_packet
from .workflow import run_validate_task_structure as run_validate_task_structure
from .workflow import (
    validate_task_structure_payload as validate_task_structure_payload,
)

__all__ = [
    "MAX_DOCUMENTATION_SKILLS",
    "MAX_TASK_SKILLS",
    "PACKAGED_SCHEMA_FILENAME",
    "AutoFixResult",
    "DiagnosticLevel",
    "ExecutionStepModel",
    "InvalidTaskPacketError",
    "PlanningContext",
    "PlanningContextModel",
    "RenderValidationError",
    "TaskCriterion",
    "TaskDependency",
    "TaskDependencyModel",
    "TaskDiagnostic",
    "TaskItem",
    "TaskItemModel",
    "TaskPacket",
    "TaskPacketDocument",
    "TaskPacketError",
    "TaskPacketSchemaError",
    "TaskStep",
    "ValidationOutcome",
    "ValidationStatus",
    "auto_fix",
    "auto_fix_task_structure",
    "default_repo_root",
    "find_repo_root",
    "format_root_errors",
    "initialize_task_packet",
    "inline_text",
    "load_task_packet_schema",
    "parse_task_packet",
    "parse_task_packet_json",
    "render_markdown_text",
    "render_task_markdown",
    "repair_task_skills",
    "root_schema_errors",
    "run_validate_task_structure",
    "task_packet_to_dict",
    "validate",
    "validate_post_schema",
    "validate_root",
    "validate_task_graph",
    "validate_task_structure_payload",
    "validate_typed_packet",
    "validate_typed_task_graph",
]
