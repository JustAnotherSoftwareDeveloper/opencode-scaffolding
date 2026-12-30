"""Task packet schema, DAG, predecessor-read, and tasks.md parity checks."""

from __future__ import annotations

import fnmatch
import json
import re
from collections.abc import Mapping
from typing import TYPE_CHECKING, Final, cast

from lib.fs import FileBoundaryError, FileReadError, read_utf8_text
from lib.markdown import extract_headings
from lib.task_packets import (
    TaskCriterion,
    TaskPacketSchemaError,
    inline_text,
    load_task_packet_schema,
    validate,
    validate_task_graph,
)

from .models import (
    AuditStatus,
    CheckFamily,
    CheckResult,
    FindingStatus,
    make_diagnostic,
    rollup_status,
)

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from lib.task_packets import TaskDiagnostic

    from .models import AuditDiagnostic

TASK_CHECK_NAME: Final[str] = "Task structure and dependency graph"
_TASK_HEADING_RE: Final[re.Pattern[str]] = re.compile(r"^Task \d+ — (\S+)$")


def _normalize_glob_path(raw: str) -> str:
    cleaned = raw.strip().strip("`").replace("\\", "/")
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return cleaned


def _segments_match(
    pat_parts: Sequence[str],
    cand_parts: Sequence[str],
) -> bool:
    cand_len = len(cand_parts)
    # dp[j] tracks whether pat_parts[:i] matches cand_parts[:j] without backtracking.
    dp = [False] * (cand_len + 1)
    dp[0] = True
    for pat_seg in pat_parts:
        next_dp = [False] * (cand_len + 1)
        if pat_seg == "**":
            seen_true = False
            for j in range(cand_len + 1):
                if dp[j]:
                    seen_true = True
                next_dp[j] = seen_true
        else:
            for j in range(1, cand_len + 1):
                if dp[j - 1] and fnmatch.fnmatchcase(cand_parts[j - 1], pat_seg):
                    next_dp[j] = True
        dp = next_dp
    return dp[cand_len]


def bounded_path_matches(pattern: str, candidate: str) -> bool:
    """Return whether candidate matches literal or glob pattern with segment semantics.

    Supports literal equality, single-segment globs (`*`, `?`, `[...]`), and
    recursive `**` wildcards that match zero or more path segments while preserving
    suffix matching (for example, `src/**/*.py` matches `src/a/b.py` and `src/b.py`
    while rejecting `src/README.md`).

    Args:
        pattern: Literal path or glob pattern.
        candidate: Candidate workspace-relative path to test.

    Returns:
        True when candidate matches pattern, False otherwise.
    """
    pat = _normalize_glob_path(pattern)
    cand = _normalize_glob_path(candidate)
    if not pat or not cand:
        return False
    if not any(ch in pat for ch in "*?["):
        return cand == pat
    return _segments_match(pat.split("/"), cand.split("/"))


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in cast("list[object]", value) if item is not None]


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


def _check_predecessor_reads(
    tasks: Sequence[object],
    diagnostics: list[AuditDiagnostic],
) -> None:
    tasks_by_id: dict[str, Mapping[str, object]] = {}
    for raw_task in tasks:
        if not isinstance(raw_task, Mapping):
            continue
        task = cast("Mapping[str, object]", raw_task)
        raw_tid = task.get("taskId")
        if isinstance(raw_tid, str) and raw_tid:
            tasks_by_id[raw_tid] = task

    for idx, raw_task in enumerate(tasks):
        if not isinstance(raw_task, Mapping):
            continue
        task = cast("Mapping[str, object]", raw_task)
        raw_tid = task.get("taskId")
        current = raw_tid if isinstance(raw_tid, str) and raw_tid else f"task-{idx + 1}"
        reads = _string_list(task.get("filesToRead"))
        raw_deps = task.get("dependencies")
        if not isinstance(raw_deps, list):
            continue
        for raw_dep in cast("list[object]", raw_deps):
            if not isinstance(raw_dep, Mapping):
                continue
            dep = cast("Mapping[str, object]", raw_dep)
            raw_pred = dep.get("taskId")
            if not isinstance(raw_pred, str) or raw_pred == current:
                continue
            pred_task = tasks_by_id.get(raw_pred)
            if pred_task is None:
                continue
            pred_writes = _string_list(pred_task.get("filesToWrite"))
            if pred_writes and not any(
                bounded_path_matches(w, r) or bounded_path_matches(r, w)
                for w in pred_writes
                for r in reads
            ):
                diagnostics.append(
                    make_diagnostic(
                        CheckFamily.TASK_STRUCTURE,
                        FindingStatus.WARNING,
                        "PREDECESSOR-READ-MISSING",
                        f"tasks[{idx}].filesToRead",
                        f"read path matching predecessor {raw_pred} filesToWrite",
                        ", ".join(reads) or "none",
                        "dependent task may miss predecessor file handoff",
                    )
                )


def _check_tasks_md_parity(
    plan_dir: Path,
    tasks: Sequence[object],
    diagnostics: list[AuditDiagnostic],
) -> None:
    tasks_md = plan_dir / "tasks.md"
    if not tasks_md.is_file():
        return
    try:
        md_text = read_utf8_text(tasks_md, root=plan_dir)
    except (FileReadError, FileBoundaryError, UnicodeDecodeError) as exc:
        diagnostics.append(
            make_diagnostic(
                CheckFamily.TASK_STRUCTURE,
                FindingStatus.FAIL,
                "TASKS-MD-UNREADABLE",
                "tasks.md",
                "readable UTF-8 tasks.md",
                str(exc),
                "tasks.md cannot be verified against tasks.json",
            )
        )
        return

    heading_positions: dict[str, int] = {}
    for order_idx, heading in enumerate(extract_headings(md_text, level=2)):
        match = _TASK_HEADING_RE.match(heading.title)
        if match is not None:
            heading_positions.setdefault(match.group(1), order_idx)

    last_pos = -1
    for idx, raw_task in enumerate(tasks):
        if not isinstance(raw_task, Mapping):
            continue
        task = cast("Mapping[str, object]", raw_task)
        raw_tid = task.get("taskId")
        tid = raw_tid if isinstance(raw_tid, str) else ""
        raw_purpose = task.get("purpose")
        purpose = raw_purpose if isinstance(raw_purpose, str) else ""

        tid_pos = heading_positions.get(tid, -1) if tid else -1
        if tid and tid_pos == -1:
            diagnostics.append(
                make_diagnostic(
                    CheckFamily.TASK_STRUCTURE,
                    FindingStatus.FAIL,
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
                    CheckFamily.TASK_STRUCTURE,
                    FindingStatus.FAIL,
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
                    CheckFamily.TASK_STRUCTURE,
                    FindingStatus.FAIL,
                    "TASKS-MD-PURPOSE-DRIFT",
                    f"tasks.md:tasks[{idx}]",
                    f"purpose '{rendered_purpose}'",
                    "missing in tasks.md",
                    "tasks.md purpose drifted from tasks.json",
                )
            )


def check_tasks(
    plan_dir: Path,
    *,
    repo_root: Path | None = None,
) -> tuple[CheckResult, dict[str, object] | None]:
    """Verify tasks.json schema, dependency DAG, predecessor reads, and tasks.md parity.

    Args:
        plan_dir: Resolved plan snapshot directory containing `tasks.json`.
        repo_root: Optional repository root override for locating the canonical
            task-packet JSON Schema.

    Returns:
        Tuple of `(check_result, packet)` where packet is the parsed root mapping
        when `tasks.json` is a valid JSON object, or None otherwise.
    """
    diagnostics: list[AuditDiagnostic] = []
    tasks_json_path = plan_dir / "tasks.json"
    if not tasks_json_path.is_file() or tasks_json_path.is_symlink():
        diagnostics.append(
            make_diagnostic(
                CheckFamily.TASK_STRUCTURE,
                FindingStatus.BLOCKED,
                "TASKS-JSON-MISSING",
                "tasks.json",
                "readable tasks.json in planDir",
                "missing",
                "task packet cannot be audited",
            )
        )
        return (
            CheckResult(
                name=TASK_CHECK_NAME,
                status=AuditStatus.BLOCKED,
                diagnostics=tuple(diagnostics),
            ),
            None,
        )

    try:
        raw_text = read_utf8_text(tasks_json_path, root=plan_dir)
        parsed: object = json.loads(raw_text)
    except (
        FileReadError,
        FileBoundaryError,
        UnicodeDecodeError,
        json.JSONDecodeError,
    ) as exc:
        diagnostics.append(
            make_diagnostic(
                CheckFamily.TASK_STRUCTURE,
                FindingStatus.FAIL,
                "TASKS-JSON-PARSE",
                "tasks.json",
                "valid UTF-8 JSON object",
                str(exc),
                "tasks.json is malformed or unreadable",
            )
        )
        return (
            CheckResult(
                name=TASK_CHECK_NAME,
                status=AuditStatus.FAIL,
                diagnostics=tuple(diagnostics),
            ),
            None,
        )

    packet_dict: dict[str, object] | None = (
        dict(cast("Mapping[str, object]", parsed))
        if isinstance(parsed, Mapping)
        else None
    )

    try:
        schema = load_task_packet_schema(repo_root=repo_root)
    except TaskPacketSchemaError as exc:
        diagnostics.append(
            make_diagnostic(
                CheckFamily.TASK_STRUCTURE,
                FindingStatus.BLOCKED,
                "SCHEMA-UNAVAILABLE",
                "tasks.json",
                "loadable canonical task-packet schema",
                str(exc),
                "task packet schema validation cannot run",
            )
        )
        return (
            CheckResult(
                name=TASK_CHECK_NAME,
                status=AuditStatus.BLOCKED,
                diagnostics=tuple(diagnostics),
            ),
            packet_dict,
        )

    raw_tasks = packet_dict.get("tasks") if packet_dict is not None else None
    tasks: list[object] = (
        cast("list[object]", raw_tasks) if isinstance(raw_tasks, list) else []
    )

    graph_diagnostics = validate_task_graph(tasks)
    graph_formatted = {diag.formatted for diag in graph_diagnostics}

    valid, schema_errors = validate(cast("object", parsed), schema)
    if not valid:
        for err in schema_errors:
            # Skip errors already emitted with dedicated DAG criteria below.
            if err in graph_formatted:
                continue
            diagnostics.append(
                make_diagnostic(
                    CheckFamily.TASK_STRUCTURE,
                    FindingStatus.FAIL,
                    "SCHEMA-VIOLATION",
                    "tasks.json",
                    "valid TaskPacketDocument",
                    err,
                    "tasks.json violates canonical task-packet schema",
                )
            )

    diagnostics.extend(_map_graph_diagnostic(diag) for diag in graph_diagnostics)
    _check_predecessor_reads(tasks, diagnostics)
    _check_tasks_md_parity(plan_dir, tasks, diagnostics)

    return (
        CheckResult(
            name=TASK_CHECK_NAME,
            status=rollup_status(diag.status for diag in diagnostics),
            diagnostics=tuple(diagnostics),
        ),
        packet_dict,
    )
