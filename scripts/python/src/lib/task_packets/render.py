"""Deterministic Markdown renderer for canonical task-packet documents."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from lib.shared.files import atomic_write_text, create_exclusive_text
from lib.shared.schema import load_task_packet_schema, validate_json_schema

from .models import RenderValidationError


def inline_text(value: str) -> str:
    """Render one single-line value without introducing Markdown line breaks."""
    return value.replace("\\", "\\\\").replace("\r", " ").replace("\n", " ")


def render_markdown_text(data: dict[str, Any]) -> str:
    """Return the deterministic Markdown representation of *data*."""
    lines = ["# Task Plan", "", "## Summary", "", data["summary"]]
    planning = data["planningContext"]
    lines.extend(["", "## Planning Context"])
    for label, key in (
        ("Planning Skills", "planningSkills"),
        ("Assumptions", "assumptions"),
        ("Shared Contracts", "sharedContracts"),
    ):
        lines.extend(["", f"### {label}", ""])
        values = planning[key]
        lines.extend(
            [f"- {inline_text(item)}" for item in values] or ["- None."]
        )

    for index, task in enumerate(data["tasks"], start=1):
        lines.extend(
            [
                "",
                f"## Task {index} — {task['taskId']}",
                "",
                f"Purpose: {task['purpose']}",
                "",
                f"### Task {index} Context",
                "",
                task["context"],
                "",
                f"### Task {index} Contracts",
                "",
            ]
        )
        lines.extend(
            [f"- {inline_text(item)}" for item in task["contracts"]]
            or ["- None."]
        )
        lines.extend(["", f"### Task {index} Dependencies", ""])
        for dependency in task["dependencies"]:
            lines.append(
                f"- `{dependency['taskId']}` - "
                f"{inline_text(dependency['handoff'])}"
            )
        if not task["dependencies"]:
            lines.append("- None.")
        for heading, key in (
            ("Files To Read", "filesToRead"),
            ("Files To Write", "filesToWrite"),
            ("Skills", "skills"),
        ):
            lines.extend(["", f"### Task {index} {heading}", ""])
            lines.extend([f"- `{item}`" for item in task[key]] or ["- None."])
        lines.extend(["", f"### Task {index} Execution Instructions", ""])
        for step in task["executionInstructions"]:
            lines.append(f"{step['step']}. {inline_text(step['action'])}")
            if "verification" in step:
                lines.append(
                    f"   Verification: {inline_text(step['verification'])}"
                )
        lines.extend(["", f"### Task {index} Verification", ""])
        lines.extend(f"- {inline_text(item)}" for item in task["verification"])
        lines.extend(
            [
                "",
                f"### Task {index} Expected Output",
                "",
                task["expectedOutput"],
            ]
        )
    return "\n".join(lines) + "\n"


def render_task_markdown(
    data: dict[str, Any],
    output_file: Path,
    *,
    overwrite: bool = False,
    repo_root: Path | None = None,
) -> Path:
    """Validate *data* against the canonical schema and write *output_file*."""
    errors = validate_json_schema(
        data, load_task_packet_schema(repo_root=repo_root)
    )
    if errors:
        raise RenderValidationError(
            f"input failed TaskPacketDocument schema: {errors}"
        )
    if output_file.suffix != ".md":
        raise RenderValidationError("output file must use a .md suffix")

    markdown = render_markdown_text(data)
    if overwrite:
        atomic_write_text(output_file, markdown)
    else:
        create_exclusive_text(output_file, markdown)
    return output_file
