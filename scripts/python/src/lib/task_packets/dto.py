"""Pydantic v2 boundary DTOs and conversions for canonical task packets."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, ClassVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .errors import InvalidTaskPacketError
from .models import PlanningContext, TaskDependency, TaskItem, TaskPacket, TaskStep

if TYPE_CHECKING:
    from collections.abc import Mapping

StrictStr = Annotated[str, Field(strict=True)]
StrictInt = Annotated[int, Field(strict=True)]


class PlanningContextModel(BaseModel):
    """Typed boundary projection of the canonical planningContext object."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", frozen=True, populate_by_name=True
    )

    planning_skills: list[StrictStr] = Field(alias="planningSkills")
    assumptions: list[StrictStr]
    shared_contracts: list[StrictStr] = Field(alias="sharedContracts")

    def to_domain(self) -> PlanningContext:
        """Convert this boundary DTO into an immutable PlanningContext.

        Returns:
            Immutable PlanningContext value object.
        """
        return PlanningContext(
            planning_skills=tuple(self.planning_skills),
            assumptions=tuple(self.assumptions),
            shared_contracts=tuple(self.shared_contracts),
        )


class ExecutionStepModel(BaseModel):
    """Typed boundary projection of one step in executionInstructions."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", frozen=True, populate_by_name=True
    )

    step: StrictInt
    action: StrictStr
    verification: StrictStr | None = None

    def to_domain(self) -> TaskStep:
        """Convert this boundary DTO into an immutable TaskStep.

        Returns:
            Immutable TaskStep value object.
        """
        return TaskStep(
            step=self.step,
            action=self.action,
            verification=self.verification,
        )


class TaskDependencyModel(BaseModel):
    """Typed boundary projection of one directed dependency edge on a task."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", frozen=True, populate_by_name=True
    )

    task_id: StrictStr = Field(alias="taskId")
    handoff: StrictStr

    def to_domain(self) -> TaskDependency:
        """Convert this boundary DTO into an immutable TaskDependency.

        Returns:
            Immutable TaskDependency value object.
        """
        return TaskDependency(task_id=self.task_id, handoff=self.handoff)


class TaskItemModel(BaseModel):
    """Typed boundary projection of one canonical TaskPacket entry."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", frozen=True, populate_by_name=True
    )

    task_id: StrictStr = Field(alias="taskId")
    purpose: StrictStr
    context: StrictStr
    contracts: list[StrictStr]
    files_to_read: list[StrictStr] = Field(alias="filesToRead")
    files_to_write: list[StrictStr] = Field(alias="filesToWrite")
    skills: list[StrictStr]
    execution_instructions: list[ExecutionStepModel] = Field(
        alias="executionInstructions"
    )
    verification: list[StrictStr]
    expected_output: StrictStr = Field(alias="expectedOutput")
    dependencies: list[TaskDependencyModel]

    def to_domain(self) -> TaskItem:
        """Convert this boundary DTO into an immutable TaskItem.

        Returns:
            Immutable TaskItem value object.
        """
        return TaskItem(
            task_id=self.task_id,
            purpose=self.purpose,
            context=self.context,
            contracts=tuple(self.contracts),
            files_to_read=tuple(self.files_to_read),
            files_to_write=tuple(self.files_to_write),
            skills=tuple(self.skills),
            execution_instructions=tuple(
                step.to_domain() for step in self.execution_instructions
            ),
            verification=tuple(self.verification),
            expected_output=self.expected_output,
            dependencies=tuple(dep.to_domain() for dep in self.dependencies),
        )


class TaskPacketDocument(BaseModel):
    """Typed boundary DTO matching schemas/task-packet.schema.json."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", frozen=True, populate_by_name=True
    )

    summary: StrictStr
    slug: StrictStr = ""
    planning_context: PlanningContextModel = Field(alias="planningContext")
    tasks: list[TaskItemModel]

    def to_domain(self) -> TaskPacket:
        """Convert this boundary DTO into an immutable TaskPacket.

        Returns:
            Immutable TaskPacket value object.
        """
        return TaskPacket(
            summary=self.summary,
            slug=self.slug,
            planning_context=self.planning_context.to_domain(),
            tasks=tuple(task.to_domain() for task in self.tasks),
        )


def parse_task_packet(data: Mapping[str, object]) -> TaskPacket:
    """Parse a mapping into an immutable TaskPacket via Pydantic v2 validation.

    Args:
        data: Candidate task-packet mapping using canonical camelCase keys.

    Returns:
        Validated immutable TaskPacket value object.

    Raises:
        InvalidTaskPacketError: If data fails TaskPacketDocument validation.
    """
    try:
        dto = TaskPacketDocument.model_validate(data)
    except ValidationError as exc:
        raise InvalidTaskPacketError(
            f"input failed TaskPacketDocument model: {exc}"
        ) from exc
    return dto.to_domain()


def parse_task_packet_json(raw: str | bytes) -> TaskPacket:
    """Parse raw UTF-8 JSON bytes or text into an immutable TaskPacket.

    Args:
        raw: JSON text or UTF-8 bytes representing a canonical task packet.

    Returns:
        Validated immutable TaskPacket value object.

    Raises:
        InvalidTaskPacketError: If raw JSON is malformed or fails model validation.
    """
    try:
        dto = TaskPacketDocument.model_validate_json(raw)
    except ValidationError as exc:
        raise InvalidTaskPacketError(
            f"input failed TaskPacketDocument model: {exc}"
        ) from exc
    return dto.to_domain()


def _step_to_dict(step: TaskStep) -> dict[str, object]:
    payload: dict[str, object] = {"step": step.step, "action": step.action}
    if step.verification is not None:
        payload["verification"] = step.verification
    return payload


def _task_to_dict(task: TaskItem) -> dict[str, object]:
    return {
        "taskId": task.task_id,
        "purpose": task.purpose,
        "context": task.context,
        "contracts": list(task.contracts),
        "filesToRead": list(task.files_to_read),
        "filesToWrite": list(task.files_to_write),
        "skills": list(task.skills),
        "executionInstructions": [
            _step_to_dict(step) for step in task.execution_instructions
        ],
        "verification": list(task.verification),
        "expectedOutput": task.expected_output,
        "dependencies": [
            {"taskId": dep.task_id, "handoff": dep.handoff} for dep in task.dependencies
        ],
    }


def task_packet_to_dict(packet: TaskPacket) -> dict[str, object]:
    """Serialize an immutable TaskPacket into canonical camelCase JSON form.

    Args:
        packet: Immutable task-packet value object to serialize.

    Returns:
        Dictionary matching schemas/task-packet.schema.json field names.
    """
    return {
        "summary": packet.summary,
        "slug": packet.slug,
        "planningContext": {
            "planningSkills": list(packet.planning_context.planning_skills),
            "assumptions": list(packet.planning_context.assumptions),
            "sharedContracts": list(packet.planning_context.shared_contracts),
        },
        "tasks": [_task_to_dict(task) for task in packet.tasks],
    }
