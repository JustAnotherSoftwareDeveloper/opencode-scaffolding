"""Task skill-assignment reconciliation against fresh skill catalog output."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from lib.skill_catalog import SkillClass
from lib.task_packets import MAX_DOCUMENTATION_SKILLS, MAX_TASK_SKILLS

from .diagnostics import make_diagnostic, rollup_status
from .models import (
    COLLECTOR_COMMAND,
    AuditStatus,
    CheckFamily,
    CheckResult,
    FindingStatus,
)
from .skill_collector import run_fresh_collector
from .skill_verify import build_winner_maps, resolve_skill_class

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from lib.skill_catalog import Skill
    from lib.task_packets import TaskItem, TaskPacket

    from .models import AuditDiagnostic, CollectorResult

SKILL_CHECK_NAME: Final[str] = "Skill inventory reconciliation"

__all__ = [
    "SKILL_CHECK_NAME",
    "check_skills",
    "run_fresh_collector",
]


def _deduplicate_skill_names(
    skills: Sequence[str],
    task_idx: int,
    diagnostics: list[AuditDiagnostic],
) -> list[str]:
    seen_names: list[str] = []
    duplicate_names: list[str] = []
    for name in skills:
        if name in seen_names:
            duplicate_names.append(name)
        else:
            seen_names.append(name)
    if duplicate_names:
        diagnostics.append(
            make_diagnostic(
                CheckFamily.SKILL_ASSIGNMENT,
                FindingStatus.FAIL,
                "SKILL-DUPLICATE",
                f"tasks[{task_idx}].skills",
                "unique skill names per task",
                ", ".join(duplicate_names),
                "task assigns duplicate skill entries",
            )
        )
    return seen_names


def _check_task_skills(
    task_idx: int,
    task: TaskItem,
    typed_winners: Mapping[str, Skill],
    item_winners: Mapping[str, Mapping[str, object]],
    diagnostics: list[AuditDiagnostic],
) -> None:
    if not (1 <= len(task.skills) <= MAX_TASK_SKILLS):
        diagnostics.append(
            make_diagnostic(
                CheckFamily.SKILL_ASSIGNMENT,
                FindingStatus.FAIL,
                "SKILL-CARDINALITY",
                f"tasks[{task_idx}].skills",
                f"1 to {MAX_TASK_SKILLS} unique skill names",
                str(list(task.skills)),
                "task violates skill cardinality bounds",
            )
        )
        return

    seen_names = _deduplicate_skill_names(task.skills, task_idx, diagnostics)
    op_count = 0
    doc_count = 0
    for skill_name in seen_names:
        skill_class = resolve_skill_class(
            skill_name, task_idx, typed_winners, item_winners, diagnostics
        )
        if skill_class is None:
            continue
        if skill_class == SkillClass.OPERATION:
            op_count += 1
        elif skill_class == SkillClass.DOCUMENTATION:
            doc_count += 1
        else:
            diagnostics.append(
                make_diagnostic(
                    CheckFamily.SKILL_ASSIGNMENT,
                    FindingStatus.FAIL,
                    "SKILL-CLASS-INVALID",
                    f"tasks[{task_idx}].skills:{skill_name}",
                    "operation or documentation",
                    skill_class,
                    "disallowed skill class in task skills[]",
                )
            )

    if op_count != 1 or doc_count > MAX_DOCUMENTATION_SKILLS:
        diagnostics.append(
            make_diagnostic(
                CheckFamily.SKILL_ASSIGNMENT,
                FindingStatus.FAIL,
                "SKILL-COMPOSITION",
                f"tasks[{task_idx}].skills",
                f"1 operation owner + 0..{MAX_DOCUMENTATION_SKILLS} "
                "documentation skills",
                f"{op_count} operation, {doc_count} documentation",
                "task violates single-operation ownership rule",
            )
        )


def check_skills(
    packet: TaskPacket | None,
    collector: CollectorResult,
) -> CheckResult:
    """Reconcile task `skills` assignments against fresh skill catalog output.

    Enforces per-task cardinality, uniqueness, exact inventory membership,
    single-operation ownership, and documentation skill bounds. Reuses typed
    Skill records from in-process collection without redundant disk re-reads
    when `class_` and `selection` are already populated.

    Args:
        packet: Parsed typed TaskPacket, or None when unavailable.
        collector: Fresh CollectorResult produced by run_fresh_collector or an
            injected SkillCollectorProtocol collaborator.

    Returns:
        Immutable CheckResult summarizing all skill-assignment findings.
    """
    if not collector.ok:
        diag = make_diagnostic(
            CheckFamily.SKILL_ASSIGNMENT,
            FindingStatus.BLOCKED,
            "COLLECTOR-FAILED",
            "collect-skills",
            COLLECTOR_COMMAND,
            collector.stderr or "collector failed",
            "fresh skill inventory is unavailable",
        )
        return CheckResult(
            name=SKILL_CHECK_NAME,
            status=AuditStatus.BLOCKED,
            diagnostics=(diag,),
        )

    if packet is None:
        diag = make_diagnostic(
            CheckFamily.SKILL_ASSIGNMENT,
            FindingStatus.BLOCKED,
            "PACKET-UNAVAILABLE",
            "tasks.json",
            "readable tasks.json",
            "unavailable",
            "cannot check task skill assignments",
        )
        return CheckResult(
            name=SKILL_CHECK_NAME,
            status=AuditStatus.BLOCKED,
            diagnostics=(diag,),
        )

    typed_winners, item_winners = build_winner_maps(collector)
    diagnostics: list[AuditDiagnostic] = []
    for idx, task in enumerate(packet.tasks):
        _check_task_skills(idx, task, typed_winners, item_winners, diagnostics)

    return CheckResult(
        name=SKILL_CHECK_NAME,
        status=rollup_status(diag.status for diag in diagnostics),
        diagnostics=tuple(diagnostics),
    )
