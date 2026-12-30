"""Deterministic Markdown renderer for canonical task-packet documents."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import ValidationError

from lib.fs import atomic_write_text, create_exclusive_text
from lib.json_schema import format_issues, validate_draft7

from .dto import TaskPacketDocument, task_packet_to_dict
from .errors import RenderValidationError
from .models import TaskPacket
from .schema import load_task_packet_schema

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from .models import TaskItem


def inline_text(value: str) -> str:
    """Render one single-line value without introducing Markdown line breaks.

    Args:
        value: Raw string value to normalize onto a single Markdown line.

    Returns:
        Single-line string with backslashes escaped and CR/LF replaced by spaces.
    """
    return value.replace("\\", "\\\\").replace("\r", " ").replace("\n", " ")


def _coerce_packet(data: TaskPacket | Mapping[str, object]) -> TaskPacket:
    if isinstance(data, TaskPacket):
        return data
    try:
        return TaskPacketDocument.model_validate(data).to_domain()
    except ValidationError as exc:
        raise RenderValidationError(
            f"input failed TaskPacketDocument model: {exc}"
        ) from exc


def _render_task_section(index: int, task: TaskItem) -> list[str]:
    # Flatten purpose with inline_text so plan-audit tasks.md parity always matches.
    lines = [
        "",
        f"## Task {index} — {task.task_id}",
        "",
        f"Purpose: {inline_text(task.purpose)}",
        "",
        f"### Task {index} Context",
        "",
        task.context,
        "",
        f"### Task {index} Contracts",
        "",
    ]
    lines.extend([f"- {inline_text(item)}" for item in task.contracts] or ["- None."])
    lines.extend(["", f"### Task {index} Dependencies", ""])
    lines.extend(
        [
            f"- `{dependency.task_id}` - {inline_text(dependency.handoff)}"
            for dependency in task.dependencies
        ]
        or ["- None."]
    )
    for heading, items in (
        ("Files To Read", task.files_to_read),
        ("Files To Write", task.files_to_write),
        ("Skills", task.skills),
    ):
        lines.extend(["", f"### Task {index} {heading}", ""])
        lines.extend([f"- `{item}`" for item in items] or ["- None."])
    lines.extend(["", f"### Task {index} Execution Instructions", ""])
    for step in task.execution_instructions:
        lines.append(f"{step.step}. {inline_text(step.action)}")
        if step.verification is not None:
            lines.append(f"   Verification: {inline_text(step.verification)}")
    lines.extend(["", f"### Task {index} Verification", ""])
    lines.extend(f"- {inline_text(item)}" for item in task.verification)
    lines.extend(
        [
            "",
            f"### Task {index} Expected Output",
            "",
            task.expected_output,
        ]
    )
    return lines


def render_markdown_text(data: TaskPacket | Mapping[str, object]) -> str:
    """Render a validated canonical task packet as deterministic Markdown text.

    Propagates RenderValidationError if data cannot be parsed into
    TaskPacketDocument.

    Args:
        data: Immutable TaskPacket or canonical task-packet mapping.

    Returns:
        LF-terminated Markdown projection of the task plan.
    """
    doc = _coerce_packet(data)
    lines = ["# Task Plan", "", "## Summary", "", doc.summary]
    planning = doc.planning_context
    lines.extend(["", "## Planning Context"])
    for label, values in (
        ("Planning Skills", planning.planning_skills),
        ("Assumptions", planning.assumptions),
        ("Shared Contracts", planning.shared_contracts),
    ):
        lines.extend(["", f"### {label}", ""])
        lines.extend([f"- {inline_text(item)}" for item in values] or ["- None."])

    for index, task in enumerate(doc.tasks, start=1):
        lines.extend(_render_task_section(index, task))
    return "\n".join(lines) + "\n"


def render_task_markdown(
    data: TaskPacket | Mapping[str, object],
    output_file: Path,
    *,
    overwrite: bool = False,
    repo_root: Path | None = None,
) -> Path:
    """Validate a canonical task packet and write its Markdown projection.

    Propagates TaskPacketSchemaError if the canonical task-packet schema cannot
    be loaded, and OSError if writing the output file fails.

    Args:
        data: Immutable TaskPacket or canonical task-packet mapping to render.
        output_file: Destination `.md` file path.
        overwrite: When True, atomically replace an existing output file.
        repo_root: Optional repository root for locating the canonical schema.

    Returns:
        Destination Path written on disk.

    Raises:
        RenderValidationError: If data fails Draft-07 validation or output_file
            does not use a `.md` suffix.
        FileExistsError: If output_file already exists and overwrite is False.
    """
    schema = load_task_packet_schema(repo_root=repo_root)
    payload = task_packet_to_dict(data) if isinstance(data, TaskPacket) else data
    issues = validate_draft7(payload, schema)
    if issues:
        raise RenderValidationError(
            f"input failed TaskPacketDocument schema: {list(format_issues(issues))}"
        )
    if output_file.suffix != ".md":
        raise RenderValidationError("output file must use a .md suffix")

    markdown = render_markdown_text(data)
    if overwrite:
        atomic_write_text(output_file, markdown)
    else:
        try:
            create_exclusive_text(output_file, markdown)
        except FileExistsError as exc:
            raise FileExistsError(f"destination already exists: {output_file}") from exc
    return output_file
