"""Task-packet schema, structural, DAG, and write-target validation."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import TYPE_CHECKING, Final, cast

from pydantic import ValidationError

from lib.json_schema import format_issues, validate_draft7

from .dag import validate_task_graph, validate_typed_task_graph
from .dto import TaskPacketDocument

if TYPE_CHECKING:
    from collections.abc import Sequence

    from lib.json_schema import SchemaIssue

    from .models import TaskPacket

_PLACEHOLDER_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"<[^<>]+>|\$\{[^{}]+\}|\{\{[^{}]+\}\}"
)


def root_schema_errors(
    packet: object,
    schema: Mapping[str, object],
) -> tuple[SchemaIssue, ...]:
    """Return deterministic Draft-07 schema validation issues for a task packet.

    Args:
        packet: Candidate task-packet root value to validate.
        schema: Parsed Draft-07 JSON Schema mapping.

    Returns:
        Deterministically sorted tuple of SchemaIssue objects.

    Raises:
        SchemaError: If schema is not a valid Draft-07 specification.
    """
    return validate_draft7(packet, schema)


def format_root_errors(errors: Sequence[SchemaIssue]) -> list[str]:
    """Format JSON Schema validation issues into path-prefixed strings.

    Args:
        errors: Sequence of SchemaIssue objects to format.

    Returns:
        List of canonical diagnostic strings preserving input order.
    """
    return list(format_issues(errors))


def validate_root(
    packet: object,
    schema: Mapping[str, object],
) -> tuple[bool, list[str]]:
    """Validate a complete task-packet root against its canonical schema.

    Args:
        packet: Candidate task-packet root value to validate.
        schema: Parsed Draft-07 JSON Schema mapping.

    Returns:
        Tuple of (is_valid, formatted_errors).

    Raises:
        SchemaError: If schema is not a valid Draft-07 specification.
    """
    issues = root_schema_errors(packet, schema)
    if issues:
        return False, format_root_errors(issues)
    return True, []


def _validate_file_array(
    arr: Sequence[object],
    path: str,
    label: str,
) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    for index, item in enumerate(arr):
        if not isinstance(item, str):
            errors.append(
                f"{path}.{label}[{index}]: expected string, got {type(item).__name__}"
            )
            continue
        if item == "":
            errors.append(f"{path}.{label}[{index}]: empty string not allowed")
        elif _PLACEHOLDER_PATTERN.search(item):
            errors.append(
                f"{path}.{label}[{index}]: placeholder path not allowed: {item!r}"
            )
        elif item in seen:
            errors.append(f"{path}.{label}: duplicate entry: {item!r}")
        seen.add(item)
    return errors


def _validate_execution_steps(
    steps: Sequence[object],
    path: str,
) -> list[str]:
    errors: list[str] = []
    for expected_step, raw_step in enumerate(steps, start=1):
        step_num: object = (
            cast("Mapping[str, object]", raw_step).get("step")
            if isinstance(raw_step, Mapping)
            else None
        )
        if step_num != expected_step:
            errors.append(
                f"{path}.executionInstructions[{expected_step - 1}]: "
                f"expected step {expected_step}, got {step_num}"
            )
    return errors


def _validate_typed_steps(
    step_numbers: Sequence[int],
    path: str,
) -> list[str]:
    return [
        f"{path}.executionInstructions[{expected_step - 1}]: "
        f"expected step {expected_step}, got {step_num}"
        for expected_step, step_num in enumerate(step_numbers, start=1)
        if step_num != expected_step
    ]


def validate_typed_packet(packet: TaskPacket) -> tuple[str, ...]:
    """Run structural, file-path, and cross-task DAG checks on a typed TaskPacket.

    Args:
        packet: Parsed immutable TaskPacket domain object.

    Returns:
        Tuple of formatted structural and DAG error lines (empty when valid).
    """
    errors: list[str] = []
    for index, task in enumerate(packet.tasks):
        path = f"tasks[{index}]"
        errors.extend(
            _validate_typed_steps(
                [step.step for step in task.execution_instructions],
                path,
            )
        )
        errors.extend(_validate_file_array(task.files_to_read, path, "filesToRead"))
        errors.extend(_validate_file_array(task.files_to_write, path, "filesToWrite"))
    errors.extend(diag.formatted for diag in validate_typed_task_graph(packet.tasks))
    return tuple(errors)


def validate_post_schema(packet: Mapping[str, object]) -> list[str]:
    """Run structural, file-path, and cross-task DAG checks on a parsed root.

    Args:
        packet: Task-packet root mapping that has already passed schema validation.

    Returns:
        List of formatted structural and DAG error lines (empty when valid).
    """
    raw_tasks = packet.get("tasks")
    if not isinstance(raw_tasks, list):
        return ["tasks: expected a list of task objects"]
    tasks = cast("list[object]", raw_tasks)
    errors: list[str] = []
    for index, raw_task in enumerate(tasks):
        if not isinstance(raw_task, Mapping):
            continue
        task = cast("Mapping[str, object]", raw_task)
        path = f"tasks[{index}]"
        raw_steps = task.get("executionInstructions")
        if isinstance(raw_steps, list):
            errors.extend(
                _validate_execution_steps(cast("list[object]", raw_steps), path)
            )
        for field_name in ("filesToRead", "filesToWrite"):
            raw_arr = task.get(field_name)
            if isinstance(raw_arr, list):
                errors.extend(
                    _validate_file_array(
                        cast("list[object]", raw_arr), path, field_name
                    )
                )

    errors.extend(diag.formatted for diag in validate_task_graph(tasks))
    return errors


def validate(
    packet: object,
    schema: Mapping[str, object],
) -> tuple[bool, list[str]]:
    """Validate a complete canonical task packet against schema and invariants.

    Args:
        packet: Candidate task-packet root value to validate.
        schema: Parsed Draft-07 JSON Schema mapping.

    Returns:
        Tuple of (is_valid, formatted_errors).

    Raises:
        SchemaError: If schema is not a valid Draft-07 specification.
    """
    root_valid, root_errors = validate_root(packet, schema)
    if not root_valid:
        return False, root_errors
    if not isinstance(packet, Mapping):
        return False, ["<root>: task packet must be a JSON object"]

    packet_map = cast("Mapping[str, object]", packet)
    try:
        typed_packet = TaskPacketDocument.model_validate(packet_map).to_domain()
    except ValidationError:
        errors = validate_post_schema(packet_map)
    else:
        errors = list(validate_typed_packet(typed_packet))
    return len(errors) == 0, errors
