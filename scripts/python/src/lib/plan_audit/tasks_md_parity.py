"""Parity verification between authoritative tasks.json and rendered tasks.md."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Final

from lib.fs import FileBoundaryError, FileReadError, read_utf8_text
from lib.markdown import extract_headings
from lib.task_packets import inline_text

from .diagnostics import make_diagnostic
from .models import CheckFamily, FindingStatus

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from lib.task_packets import TaskItem

    from .models import AuditDiagnostic

_TASK_HEADING_RE: Final[re.Pattern[str]] = re.compile(r"^Task \d+ — (\S+)$")


def _check_single_task_md_parity(
    idx: int,
    task: TaskItem,
    heading_positions: dict[str, int],
    last_pos: int,
    md_text: str,
    diagnostics: list[AuditDiagnostic],
) -> int:
    tid = task.task_id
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

    rendered_purpose = inline_text(task.purpose)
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
    return last_pos


def check_tasks_md_parity(
    plan_dir: Path,
    tasks: Sequence[TaskItem],
    diagnostics: list[AuditDiagnostic],
) -> None:
    """Verify tasks.md matches tasks.json headings, order, and purpose text.

    Args:
        plan_dir: Resolved plan snapshot directory containing `tasks.md`.
        tasks: Ordered typed TaskItem records from `tasks.json`.
        diagnostics: Mutable list receiving any parity failure diagnostics.
    """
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
    for idx, task in enumerate(tasks):
        last_pos = _check_single_task_md_parity(
            idx, task, heading_positions, last_pos, md_text, diagnostics
        )
