"""Fresh skill inventory collection and task skill-assignment verification."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Final, cast

from lib.fs import FileReadError, read_utf8_text
from lib.markdown import FrontmatterError, parse_frontmatter
from lib.skill_catalog import (
    CatalogDiscoveryError,
    SkillClass,
    collect_skills,
    serialize_skill,
)
from lib.task_packets import MAX_DOCUMENTATION_SKILLS, MAX_TASK_SKILLS

from .manifest import sha256_json
from .models import (
    COLLECTOR_COMMAND,
    AuditStatus,
    CheckFamily,
    CheckResult,
    CollectorResult,
    FindingStatus,
    make_diagnostic,
    rollup_status,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from lib.skill_catalog import Skill

    from .models import AuditDiagnostic

SKILL_CHECK_NAME: Final[str] = "Skill inventory reconciliation"


def run_fresh_collector(
    project_root: Path,
    *,
    config_dir: Path | None = None,
    home_dir: Path | None = None,
    system_dir: Path | None = None,
) -> CollectorResult:
    """Run in-process fresh skill catalog discovery for operation and doc skills.

    Args:
        project_root: Resolved workspace or project root directory.
        config_dir: Optional global OpenCode config directory override.
        home_dir: Optional user home directory override.
        system_dir: Optional system config directory override.

    Returns:
        Immutable CollectorResult with serialized items, typed Skill records,
        and canonical SHA-256 digest (or failure details when discovery fails).
    """
    try:
        output = collect_skills(
            project_root=project_root,
            config_dir=config_dir,
            home_dir=home_dir,
            system_dir=system_dir,
            class_filters=(SkillClass.OPERATION, SkillClass.DOCUMENTATION),
        )
    except (CatalogDiscoveryError, OSError) as exc:
        return CollectorResult(
            ok=False,
            command=COLLECTOR_COMMAND,
            items=(),
            digest="",
            stderr=str(exc),
            skills=(),
        )
    serialized = [serialize_skill(skill) for skill in output.skills]
    return CollectorResult(
        ok=True,
        command=COLLECTOR_COMMAND,
        items=tuple(MappingProxyType(item) for item in serialized),
        digest=sha256_json(serialized),
        skills=output.skills,
    )


def _verify_on_disk_skill(
    skill_name: str,
    skill_class: str,
    raw_path: str,
    task_idx: int,
    diagnostics: list[AuditDiagnostic],
) -> None:
    skill_path = Path(raw_path)
    if not raw_path.strip() or not skill_path.is_file():
        diagnostics.append(
            make_diagnostic(
                CheckFamily.SKILL_ASSIGNMENT,
                FindingStatus.FAIL,
                "SKILL-PATH-MISSING",
                f"tasks[{task_idx}].skills:{skill_name}",
                "readable SKILL.md",
                raw_path,
                "collector winner path does not exist",
            )
        )
        return

    try:
        text = read_utf8_text(skill_path)
        fm_result = parse_frontmatter(text)
    except (FileReadError, UnicodeDecodeError, FrontmatterError) as exc:
        diagnostics.append(
            make_diagnostic(
                CheckFamily.SKILL_ASSIGNMENT,
                FindingStatus.FAIL,
                "SKILL-METADATA-MISMATCH",
                f"tasks[{task_idx}].skills:{skill_name}",
                f"name={skill_name}, class={skill_class}",
                str(exc),
                "SKILL.md metadata disagrees with collector",
            )
        )
        return

    fm = fm_result.data
    if fm is None or fm.get("name") != skill_name or fm.get("class") != skill_class:
        actual_meta = (
            "missing frontmatter"
            if fm is None
            else f"name={fm.get('name')}, class={fm.get('class')}"
        )
        diagnostics.append(
            make_diagnostic(
                CheckFamily.SKILL_ASSIGNMENT,
                FindingStatus.FAIL,
                "SKILL-METADATA-MISMATCH",
                f"tasks[{task_idx}].skills:{skill_name}",
                f"name={skill_name}, class={skill_class}",
                actual_meta,
                "SKILL.md metadata disagrees with collector",
            )
        )


def check_skills(
    packet: Mapping[str, object] | None,
    collector: CollectorResult,
) -> CheckResult:
    """Reconcile task `skills` assignments against fresh skill catalog output.

    Enforces per-task cardinality, uniqueness, exact inventory membership,
    single-operation ownership, and documentation skill bounds. Reuses typed
    Skill records from in-process collection without redundant disk re-reads
    when `class_` and `selection` are already populated.

    Args:
        packet: Parsed tasks.json root mapping, or None when unavailable.
        collector: Fresh CollectorResult produced by run_fresh_collector or an
            injected SkillCollectorProtocol collaborator.

    Returns:
        Immutable CheckResult summarizing all skill-assignment findings.
    """
    diagnostics: list[AuditDiagnostic] = []
    if not collector.ok:
        diagnostics.append(
            make_diagnostic(
                CheckFamily.SKILL_ASSIGNMENT,
                FindingStatus.BLOCKED,
                "COLLECTOR-FAILED",
                "collect-skills",
                COLLECTOR_COMMAND,
                collector.stderr or "collector failed",
                "fresh skill inventory is unavailable",
            )
        )
        return CheckResult(
            name=SKILL_CHECK_NAME,
            status=AuditStatus.BLOCKED,
            diagnostics=tuple(diagnostics),
        )

    if packet is None:
        diagnostics.append(
            make_diagnostic(
                CheckFamily.SKILL_ASSIGNMENT,
                FindingStatus.BLOCKED,
                "PACKET-UNAVAILABLE",
                "tasks.json",
                "readable tasks.json",
                "unavailable",
                "cannot check task skill assignments",
            )
        )
        return CheckResult(
            name=SKILL_CHECK_NAME,
            status=AuditStatus.BLOCKED,
            diagnostics=tuple(diagnostics),
        )

    typed_winners: dict[str, Skill] = {}
    for skill in collector.skills:
        key = skill.id or skill.name
        if key:
            typed_winners[key] = skill

    item_winners: dict[str, Mapping[str, object]] = {}
    for item in collector.items:
        raw_key = item.get("id") or item.get("name")
        if isinstance(raw_key, str) and raw_key:
            item_winners[raw_key] = item

    raw_tasks = packet.get("tasks")
    tasks: Sequence[object] = (
        cast("list[object]", raw_tasks) if isinstance(raw_tasks, list) else ()
    )

    for idx, raw_task in enumerate(tasks):
        if not isinstance(raw_task, Mapping):
            continue
        task = cast("Mapping[str, object]", raw_task)
        raw_skills = task.get("skills")
        skills_list = (
            cast("list[object]", raw_skills) if isinstance(raw_skills, list) else None
        )
        if skills_list is None or not (1 <= len(skills_list) <= MAX_TASK_SKILLS):
            diagnostics.append(
                make_diagnostic(
                    CheckFamily.SKILL_ASSIGNMENT,
                    FindingStatus.FAIL,
                    "SKILL-CARDINALITY",
                    f"tasks[{idx}].skills",
                    f"1 to {MAX_TASK_SKILLS} unique skill names",
                    str(cast("object", raw_skills)),
                    "task violates skill cardinality bounds",
                )
            )
            continue

        seen_names: list[str] = []
        duplicate_names: list[str] = []
        for entry in skills_list:
            name = str(entry)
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
                    f"tasks[{idx}].skills",
                    "unique skill names per task",
                    ", ".join(duplicate_names),
                    "task assigns duplicate skill entries",
                )
            )

        op_count = 0
        doc_count = 0
        for skill_name in seen_names:
            typed_skill = typed_winners.get(skill_name)
            record = item_winners.get(skill_name)
            if (
                typed_skill is not None
                and typed_skill.class_ is not None
                and typed_skill.selection is not None
            ):
                # Trust in-process parsed Skill records that already carry verified
                # class and selection metadata without re-reading SKILL.md.
                skill_class = typed_skill.class_.value
            elif typed_skill is not None:
                skill_class = (
                    typed_skill.class_.value if typed_skill.class_ is not None else ""
                )
                _verify_on_disk_skill(
                    skill_name, skill_class, typed_skill.path, idx, diagnostics
                )
            elif record is not None:
                skill_class = str(record.get("class", ""))
                raw_path = str(record.get("path", ""))
                _verify_on_disk_skill(
                    skill_name, skill_class, raw_path, idx, diagnostics
                )
            else:
                diagnostics.append(
                    make_diagnostic(
                        CheckFamily.SKILL_ASSIGNMENT,
                        FindingStatus.FAIL,
                        "SKILL-NOT-FOUND",
                        f"tasks[{idx}].skills:{skill_name}",
                        "exact fresh collector winner",
                        "not in operation/documentation inventory",
                        "assigned skill is missing or wrong class",
                    )
                )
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
                        f"tasks[{idx}].skills:{skill_name}",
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
                    f"tasks[{idx}].skills",
                    f"1 operation owner + 0..{MAX_DOCUMENTATION_SKILLS} "
                    "documentation skills",
                    f"{op_count} operation, {doc_count} documentation",
                    "task violates single-operation ownership rule",
                )
            )

    return CheckResult(
        name=SKILL_CHECK_NAME,
        status=rollup_status(diag.status for diag in diagnostics),
        diagnostics=tuple(diagnostics),
    )
