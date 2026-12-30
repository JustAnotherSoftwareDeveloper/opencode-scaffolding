"""Task packet schema, DAG, predecessor-read, and tasks.md parity checks."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Final

from lib.fs import FileBoundaryError, FileReadError, read_utf8_text
from lib.task_packets import (
    TaskCriterion,
    TaskPacketSchemaError,
    load_task_packet_schema,
    validate,
    validate_task_graph,
    validate_typed_task_graph,
)

from .diagnostics import make_diagnostic, rollup_status
from .models import AuditStatus, CheckFamily, CheckResult, FindingStatus
from .path_match import bounded_path_matches
from .task_loader import coerce_audit_packet
from .tasks_md_parity import check_tasks_md_parity

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from lib.task_packets import TaskDiagnostic, TaskItem, TaskPacket

    from .models import AuditDiagnostic

TASK_CHECK_NAME: Final[str] = "Task structure and dependency graph"

__all__ = [
    "TASK_CHECK_NAME",
    "bounded_path_matches",
    "check_tasks",
]


def _map_graph_diagnostic(diag: TaskDiagnostic) -> AuditDiagnostic:
    if diag.criterion is TaskCriterion.IDENTITY:
        return make_diagnostic(
            CheckFamily.TASK_STRUCTURE,
            FindingStatus.FAIL,
            "DUPLICATE-TASK-ID",
            diag.path,
            "unique taskId",
            diag.message,
            "dependency targets are ambiguous",
        )
    if diag.criterion is TaskCriterion.DEPENDENCY_REFERENCE:
        return make_diagnostic(
            CheckFamily.TASK_STRUCTURE,
            FindingStatus.FAIL,
            "INVALID-DEPENDENCY",
            diag.path,
            "existing distinct taskId",
            diag.message,
            "dependency reference is invalid",
        )
    if diag.criterion is TaskCriterion.DEPENDENCY_CYCLE:
        return make_diagnostic(
            CheckFamily.TASK_STRUCTURE,
            FindingStatus.FAIL,
            "DEPENDENCY-CYCLE",
            diag.path,
            "acyclic dependency graph",
            diag.message,
            "tasks cannot execute in dependency order",
        )
    return make_diagnostic(
        CheckFamily.TASK_STRUCTURE,
        FindingStatus.FAIL,
        "WRITE-TARGET-CONFLICT",
        diag.path,
        "serialized or disjoint filesToWrite targets",
        diag.message,
        "concurrent tasks write the same target file",
    )


def _has_matching_read(
    pred_writes: Sequence[str],
    reads: Sequence[str],
) -> bool:
    return any(
        bounded_path_matches(write_pat, read_pat)
        or bounded_path_matches(read_pat, write_pat)
        for write_pat in pred_writes
        for read_pat in reads
    )


def _check_predecessor_reads(
    tasks: Sequence[TaskItem],
    diagnostics: list[AuditDiagnostic],
) -> None:
    tasks_by_id = {task.task_id: task for task in tasks if task.task_id}
    for idx, task in enumerate(tasks):
        current = task.task_id or f"task-{idx + 1}"
        for dep in task.dependencies:
            if dep.task_id == current:
                continue
            pred_task = tasks_by_id.get(dep.task_id)
            if pred_task is None or not pred_task.files_to_write:
                continue
            if not _has_matching_read(pred_task.files_to_write, task.files_to_read):
                diagnostics.append(
                    make_diagnostic(
                        CheckFamily.TASK_STRUCTURE,
                        FindingStatus.WARNING,
                        "PREDECESSOR-READ-MISSING",
                        f"tasks[{idx}].filesToRead",
                        f"read path matching predecessor {dep.task_id} filesToWrite",
                        ", ".join(task.files_to_read) or "none",
                        "dependent task may miss predecessor file handoff",
                    )
                )


def _load_parsed_tasks_json(
    plan_dir: Path,
) -> tuple[object | None, CheckResult | None]:
    tasks_json_path = plan_dir / "tasks.json"
    if not tasks_json_path.is_file() or tasks_json_path.is_symlink():
        diag = make_diagnostic(
            CheckFamily.TASK_STRUCTURE,
            FindingStatus.BLOCKED,
            "TASKS-JSON-MISSING",
            "tasks.json",
            "readable tasks.json in planDir",
            "missing",
            "task packet cannot be audited",
        )
        return None, CheckResult(
            name=TASK_CHECK_NAME,
            status=AuditStatus.BLOCKED,
            diagnostics=(diag,),
        )
    try:
        raw_text = read_utf8_text(tasks_json_path, root=plan_dir)
        return json.loads(raw_text), None
    except (
        FileReadError,
        FileBoundaryError,
        UnicodeDecodeError,
        json.JSONDecodeError,
    ) as exc:
        diag = make_diagnostic(
            CheckFamily.TASK_STRUCTURE,
            FindingStatus.FAIL,
            "TASKS-JSON-PARSE",
            "tasks.json",
            "valid UTF-8 JSON object",
            str(exc),
            "tasks.json is malformed or unreadable",
        )
        return None, CheckResult(
            name=TASK_CHECK_NAME,
            status=AuditStatus.FAIL,
            diagnostics=(diag,),
        )


def check_tasks(
    plan_dir: Path,
    *,
    repo_root: Path | None = None,
) -> tuple[CheckResult, TaskPacket | None]:
    """Verify tasks.json schema, dependency DAG, predecessor reads, and tasks.md parity.

    Args:
        plan_dir: Resolved plan snapshot directory containing `tasks.json`.
        repo_root: Optional repository root override for locating the canonical
            task-packet JSON Schema.

    Returns:
        Tuple of `(check_result, packet)` where packet is a typed TaskPacket when
        `tasks.json` is a valid JSON object, or None otherwise.
    """
    parsed, load_error = _load_parsed_tasks_json(plan_dir)
    if load_error is not None:
        return load_error, None

    packet, raw_tasks, is_strict = coerce_audit_packet(parsed)
    try:
        schema = load_task_packet_schema(repo_root=repo_root)
    except TaskPacketSchemaError as exc:
        diag = make_diagnostic(
            CheckFamily.TASK_STRUCTURE,
            FindingStatus.BLOCKED,
            "SCHEMA-UNAVAILABLE",
            "tasks.json",
            "loadable canonical task-packet schema",
            str(exc),
            "task packet schema validation cannot run",
        )
        return (
            CheckResult(
                name=TASK_CHECK_NAME,
                status=AuditStatus.BLOCKED,
                diagnostics=(diag,),
            ),
            packet,
        )

    tasks = packet.tasks if packet is not None else ()
    graph_diagnostics = (
        validate_typed_task_graph(tasks)
        if is_strict
        else validate_task_graph(raw_tasks)
    )
    graph_formatted = {diag.formatted for diag in graph_diagnostics}

    diagnostics: list[AuditDiagnostic] = []
    valid, schema_errors = validate(parsed, schema)
    if not valid:
        diagnostics.extend(
            make_diagnostic(
                CheckFamily.TASK_STRUCTURE,
                FindingStatus.FAIL,
                "SCHEMA-VIOLATION",
                "tasks.json",
                "valid TaskPacketDocument",
                err,
                "tasks.json violates canonical task-packet schema",
            )
            for err in schema_errors
            # Skip errors already emitted with dedicated DAG criteria below.
            if err not in graph_formatted
        )

    diagnostics.extend(_map_graph_diagnostic(diag) for diag in graph_diagnostics)
    _check_predecessor_reads(tasks, diagnostics)
    check_tasks_md_parity(plan_dir, tasks, diagnostics)

    return (
        CheckResult(
            name=TASK_CHECK_NAME,
            status=rollup_status(diag.status for diag in diagnostics),
            diagnostics=tuple(diagnostics),
        ),
        packet,
    )
