"""Domain constants, enums, and immutable core models for task packets."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Final

MAX_DOCUMENTATION_SKILLS: Final[int] = 3
MAX_TASK_SKILLS: Final[int] = 1 + MAX_DOCUMENTATION_SKILLS


class DiagnosticLevel(StrEnum):
    """Severity levels emitted by task-packet graph and structural checks."""

    ERROR = "ERROR"
    WARNING = "WARNING"


class TaskCriterion(StrEnum):
    """Canonical invariant identifiers reported in task-graph diagnostics."""

    IDENTITY = "identity"
    DEPENDENCY_REFERENCE = "dependency-reference"
    DEPENDENCY_CYCLE = "dependency-cycle"
    WRITE_TARGET_CONFLICT = "write-target-conflict"


class ValidationStatus(StrEnum):
    """Outcome categories produced by the validate-task-structure workflow."""

    VALID = "valid"
    INVALID = "invalid"
    USAGE_ERROR = "usage_error"
    ENVIRONMENT_ERROR = "environment_error"


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskDiagnostic:
    """Structured invariant violation emitted during task-graph validation.

    Attributes:
        level: Severity level of the diagnostic.
        criterion: Canonical invariant identifier for the rule that failed.
        path: JSON-like path identifying the offending task or field.
        message: Actionable description of the defect and remediation.
    """

    level: DiagnosticLevel
    criterion: TaskCriterion
    path: str
    message: str

    @property
    def formatted(self) -> str:
        """Canonical single-line diagnostic string matching CLI validator output."""
        return f"{self.level} [{self.criterion}] {self.path}: {self.message}"


@dataclass(frozen=True, slots=True, kw_only=True)
class AutoFixResult:
    """Outcome of bounded skills-only autofix on a task-packet state file.

    Attributes:
        valid: Whether the resulting task packet passes schema and graph validation.
        fixed: Whether the state file was modified and atomically rewritten.
        errors: Validation diagnostic lines when valid is False.
    """

    valid: bool
    fixed: bool = False
    errors: tuple[str, ...] = ()

    def to_payload(self) -> dict[str, object]:
        """Serialize the autofix result into the canonical CLI JSON envelope.

        Returns:
            Dictionary matching the validate-task-structure JSON output schema.
        """
        if self.valid:
            return {"valid": True, "fixed": self.fixed}
        return {"valid": False, "errors": list(self.errors)}


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationOutcome:
    """Pure result envelope for the validate-task-structure workflow.

    Attributes:
        status: High-level outcome category for CLI exit-code mapping.
        payload: JSON-serializable stdout payload when status is VALID or INVALID.
        error_message: Diagnostic text for stderr on USAGE_ERROR or ENVIRONMENT_ERROR.
    """

    status: ValidationStatus
    payload: dict[str, object] | None = None
    error_message: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class PlanningContext:
    """Immutable cross-task planning context extracted from a task packet.

    Attributes:
        planning_skills: Names of planning skills loaded during decomposition.
        assumptions: Concrete assumptions adopted during decomposition.
        shared_contracts: Cross-task invariants shared by multiple tasks.
    """

    planning_skills: tuple[str, ...]
    assumptions: tuple[str, ...]
    shared_contracts: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskStep:
    """Immutable execution instruction step inside a task item.

    Attributes:
        step: One-based sequential step number.
        action: Concrete action to perform in this step.
        verification: Optional per-step verification check.
    """

    step: int
    action: str
    verification: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskDependency:
    """Immutable directed dependency edge between tasks.

    Attributes:
        task_id: Identifier of the predecessor task.
        handoff: Artifact, finding, or contract consumed from the predecessor.
    """

    task_id: str
    handoff: str


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskItem:
    """Immutable core representation of one canonical task entry.

    Attributes:
        task_id: Stable identifier for this task within the packet.
        purpose: Single concrete outcome this task accomplishes.
        context: Observed facts, constraints, and non-goals.
        contracts: Concrete agreements honored or exposed by this task.
        files_to_read: Minimum starting files the worker must read first.
        files_to_write: Bounded file paths or patterns owned by this task.
        skills: Owner skill followed by zero to three documentation skills.
        execution_instructions: Ordered execution steps for this task.
        verification: Runnable checks or acceptance criteria.
        expected_output: Required deliverable content description.
        dependencies: Directed predecessor dependency edges.
    """

    task_id: str
    purpose: str
    context: str
    contracts: tuple[str, ...]
    files_to_read: tuple[str, ...]
    files_to_write: tuple[str, ...]
    skills: tuple[str, ...]
    execution_instructions: tuple[TaskStep, ...]
    verification: tuple[str, ...]
    expected_output: str
    dependencies: tuple[TaskDependency, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskPacket:
    """Immutable core representation of a canonical task-packet document.

    Attributes:
        summary: Concise overview of the request, goal, scope, and constraints.
        slug: Lowercase ASCII kebab-case identity for the packet.
        planning_context: Cross-task planning skills, assumptions, and contracts.
        tasks: Ordered tuple of task items satisfying the request.
    """

    summary: str
    slug: str
    planning_context: PlanningContext
    tasks: tuple[TaskItem, ...]
