"""Domain constants, immutable diagnostics, and Pydantic DTOs for task packets."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import ClassVar, Final

from pydantic import BaseModel, ConfigDict, Field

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


class PlanningContextModel(BaseModel):
    """Typed projection of the canonical planningContext object."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", frozen=True, populate_by_name=True
    )

    planning_skills: tuple[str, ...] = Field(alias="planningSkills")
    assumptions: tuple[str, ...]
    shared_contracts: tuple[str, ...] = Field(alias="sharedContracts")


class ExecutionStepModel(BaseModel):
    """Typed projection of one step in executionInstructions."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", frozen=True, populate_by_name=True
    )

    step: int
    action: str
    verification: str | None = None


class TaskDependencyModel(BaseModel):
    """Typed projection of one directed dependency edge on a task."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", frozen=True, populate_by_name=True
    )

    task_id: str = Field(alias="taskId")
    handoff: str


class TaskItemModel(BaseModel):
    """Typed projection of one canonical TaskPacket entry."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", frozen=True, populate_by_name=True
    )

    task_id: str = Field(alias="taskId")
    purpose: str
    context: str
    contracts: tuple[str, ...]
    files_to_read: tuple[str, ...] = Field(alias="filesToRead")
    files_to_write: tuple[str, ...] = Field(alias="filesToWrite")
    skills: tuple[str, ...]
    execution_instructions: tuple[ExecutionStepModel, ...] = Field(
        alias="executionInstructions"
    )
    verification: tuple[str, ...]
    expected_output: str = Field(alias="expectedOutput")
    dependencies: tuple[TaskDependencyModel, ...]


class TaskPacketDocument(BaseModel):
    """Typed boundary DTO matching schemas/task-packet.schema.json."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", frozen=True, populate_by_name=True
    )

    summary: str
    slug: str = ""
    planning_context: PlanningContextModel = Field(alias="planningContext")
    tasks: tuple[TaskItemModel, ...]
