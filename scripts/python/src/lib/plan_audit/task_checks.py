"""Task packet schema, DAG, predecessor-read, and tasks.md parity checks."""

from __future__ import annotations

import fnmatch
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from lib.shared.schema import load_task_packet_schema
from lib.task_packets import inline_text, validate_root

from .models import (
    AuditDiagnostic,
    CheckResult,
    make_diagnostic,
    rollup_status,
)


def bounded_path_matches(pattern: str, candidate: str) -> bool:
    """Return whether *candidate* matches literal or glob *pattern*."""
    pat = pattern.strip().strip("`").replace("\\", "/")
    cand = candidate.strip().strip("`").replace("\\", "/")
    if not pat or not cand:
        return False
    if "**" in pat:
        prefix = pat.split("**", 1)[0].rstrip("/")
        return cand == prefix or cand.startswith(prefix + "/")
    if any(ch in pat for ch in "*?["):
        return fnmatch.fnmatch(cand, pat)
    return cand == pat


def _check_tasks_md_parity(
    plan_dir: Path,
    tasks: list[Any],
    diagnostics: list[AuditDiagnostic],
) -> None:
    tasks_md = plan_dir / "tasks.md"
    if not tasks_md.is_file():
        return
    md_text = tasks_md.read_text(encoding="utf-8")
    last_pos = -1
    for idx, task in enumerate(tasks):
        if not isinstance(task, Mapping):
            continue
        tid = str(task.get("taskId", ""))
        purpose = str(task.get("purpose", ""))
        tid_pos = md_text.find(tid) if tid else -1
        if tid and tid_pos == -1:
            diagnostics.append(
                make_diagnostic(
                    "TS",
                    "FAIL",
                    "TASKS-MD-DRIFT",
                    f"tasks.md:tasks[{idx}]",
                    f"taskId '{tid}' in tasks.md",
                    "missing",
                    "tasks.md drifted from authoritative tasks.json",
                )
            )
        elif tid and tid_pos < last_pos:
            diagnostics.append(
                make_diagnostic(
                    "TS",
                    "FAIL",
                    "TASKS-MD-ORDER",
                    f"tasks.md:tasks[{idx}]",
                    f"taskId '{tid}' in tasks.json order",
                    "out of order",
                    "tasks.md task order drifted from tasks.json",
                )
            )
        elif tid:
            last_pos = tid_pos
        rendered_purpose = inline_text(purpose)
        if rendered_purpose and rendered_purpose not in md_text:
            diagnostics.append(
                make_diagnostic(
                    "TS",
                    "FAIL",
                    "TASKS-MD-PURPOSE-DRIFT",
                    f"tasks.md:tasks[{idx}]",
                    f"purpose '{purpose}'",
                    "missing in tasks.md",
                    "tasks.md purpose drifted from tasks.json",
                )
            )


def check_tasks(
    plan_dir: Path,
    *,
    repo_root: Path | None = None,
) -> tuple[CheckResult, dict[str, Any] | None]:
    """Verify tasks.json schema, dependency DAG, reads, and tasks.md parity."""
    diagnostics: list[AuditDiagnostic] = []
    tasks_json_path = plan_dir / "tasks.json"
    if not tasks_json_path.is_file():
        diagnostics.append(
            make_diagnostic(
                "TS",
                "BLOCKED",
                "TASKS-JSON-MISSING",
                "tasks.json",
                "readable tasks.json in planDir",
                "missing",
                "task packet cannot be audited",
            )
        )
        return (
            CheckResult(
                "Task structure and dependency graph", "BLOCKED", diagnostics
            ),
            None,
        )

    try:
        packet = json.loads(tasks_json_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        diagnostics.append(
            make_diagnostic(
                "TS",
                "FAIL",
                "TASKS-JSON-PARSE",
                "tasks.json",
                "valid JSON object",
                str(exc),
                "tasks.json is malformed",
            )
        )
        return (
            CheckResult(
                "Task structure and dependency graph", "FAIL", diagnostics
            ),
            None,
        )

    schema = load_task_packet_schema(repo_root=repo_root)
    valid, schema_errors = validate_root(packet, schema)
    if not valid:
        for err in schema_errors:
            diagnostics.append(
                make_diagnostic(
                    "TS",
                    "FAIL",
                    "SCHEMA-VIOLATION",
                    "tasks.json",
                    "valid TaskPacketDocument",
                    err,
                    "tasks.json violates canonical task-packet schema",
                )
            )

    tasks = packet.get("tasks", []) if isinstance(packet, dict) else []
    identities: dict[str, int] = {}
    for idx, task in enumerate(tasks):
        if not isinstance(task, Mapping):
            continue
        tid = str(task.get("taskId") or f"task-{idx + 1}")
        if tid in identities:
            diagnostics.append(
                make_diagnostic(
                    "TS",
                    "FAIL",
                    "DUPLICATE-TASK-ID",
                    f"tasks[{idx}].taskId",
                    "unique taskId",
                    tid,
                    "dependency targets are ambiguous",
                )
            )
        identities[tid] = idx

    graph: dict[str, list[str]] = {tid: [] for tid in identities}
    for idx, task in enumerate(tasks):
        if not isinstance(task, Mapping):
            continue
        current = str(task.get("taskId") or f"task-{idx + 1}")
        reads = [str(item) for item in task.get("filesToRead", [])]
        for dep in task.get("dependencies", []) or []:
            pred = (
                str(dep.get("taskId", "")) if isinstance(dep, Mapping) else ""
            )
            if pred not in identities or pred == current:
                diagnostics.append(
                    make_diagnostic(
                        "TS",
                        "FAIL",
                        "INVALID-DEPENDENCY",
                        f"tasks[{idx}].dependencies",
                        "existing distinct taskId",
                        pred or "<empty>",
                        "dependency reference is invalid",
                    )
                )
                continue
            graph[current].append(pred)
            pred_writes = [
                str(item)
                for item in tasks[identities[pred]].get("filesToWrite", [])
            ]
            if pred_writes and not any(
                bounded_path_matches(w, r) for w in pred_writes for r in reads
            ):
                diagnostics.append(
                    make_diagnostic(
                        "TS",
                        "WARNING",
                        "PREDECESSOR-READ-MISSING",
                        f"tasks[{idx}].filesToRead",
                        f"read path matching predecessor {pred} filesToWrite",
                        ", ".join(reads) or "none",
                        "dependent task may miss predecessor file handoff",
                    )
                )

    visiting: set[str] = set()
    visited: set[str] = set()
    reported_cycles: set[str] = set()

    def _visit(node: str) -> None:
        if node in visiting:
            if node not in reported_cycles:
                reported_cycles.add(node)
                diagnostics.append(
                    make_diagnostic(
                        "TS",
                        "FAIL",
                        "DEPENDENCY-CYCLE",
                        node,
                        "acyclic dependency graph",
                        f"cycle involving {node}",
                        "tasks cannot execute in dependency order",
                    )
                )
            return
        if node in visited:
            return
        visiting.add(node)
        for pred in graph[node]:
            _visit(pred)
        visiting.remove(node)
        visited.add(node)

    for node in graph:
        _visit(node)

    _check_tasks_md_parity(plan_dir, tasks, diagnostics)
    return (
        CheckResult(
            "Task structure and dependency graph",
            rollup_status(d.status for d in diagnostics),
            diagnostics,
        ),
        packet if isinstance(packet, dict) else None,
    )
