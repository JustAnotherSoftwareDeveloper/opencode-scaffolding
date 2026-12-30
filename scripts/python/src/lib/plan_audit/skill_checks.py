"""Fresh skill inventory collection and task skill-assignment checks."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from lib.shared.files import sha256_json
from lib.skill_catalog import CatalogDiscoveryError, collect_skills
from lib.task_packets.models import (
    MAX_DOCUMENTATION_SKILLS,
    MAX_TASK_SKILLS,
)

from .models import (
    COLLECTOR_COMMAND,
    AuditDiagnostic,
    CheckResult,
    CollectorResult,
    make_diagnostic,
    rollup_status,
)
from .proposal_checks import parse_frontmatter


def run_fresh_collector(
    project_root: Path,
    *,
    config_dir: Path | None = None,
    home_dir: Path | None = None,
    system_dir: Path | None = None,
) -> CollectorResult:
    """Run in-process fresh skill catalog discovery for operation/doc skills."""
    try:
        output = collect_skills(
            project_root=project_root,
            config_dir=config_dir,
            home_dir=home_dir,
            system_dir=system_dir,
            class_filters=("operation", "documentation"),
        )
    except (CatalogDiscoveryError, OSError) as exc:
        return CollectorResult(
            ok=False,
            command=COLLECTOR_COMMAND,
            items=[],
            digest="",
            stderr=str(exc),
        )
    items = [skill.to_dict() for skill in output.skills]
    return CollectorResult(
        ok=True,
        command=COLLECTOR_COMMAND,
        items=items,
        digest=sha256_json(items),
    )


def check_skills(
    packet: dict[str, Any] | None,
    collector: CollectorResult,
) -> CheckResult:
    """Reconcile task ``skills`` assignments against fresh collector output."""
    diagnostics: list[AuditDiagnostic] = []
    if not collector.ok:
        diagnostics.append(
            make_diagnostic(
                "SA",
                "BLOCKED",
                "COLLECTOR-FAILED",
                "collect-skills",
                COLLECTOR_COMMAND,
                collector.stderr or "collector failed",
                "fresh skill inventory is unavailable",
            )
        )
        return CheckResult(
            "Skill inventory reconciliation", "BLOCKED", diagnostics
        )

    if packet is None:
        diagnostics.append(
            make_diagnostic(
                "SA",
                "BLOCKED",
                "PACKET-UNAVAILABLE",
                "tasks.json",
                "readable tasks.json",
                "unavailable",
                "cannot check task skill assignments",
            )
        )
        return CheckResult(
            "Skill inventory reconciliation", "BLOCKED", diagnostics
        )

    winners: dict[str, dict[str, Any]] = {}
    for item in collector.items:
        key = item.get("id") or item.get("name")
        if isinstance(key, str) and key:
            winners[key] = item

    for idx, task in enumerate(packet.get("tasks", []) or []):
        if not isinstance(task, Mapping):
            continue
        skills = task.get("skills", [])
        if not isinstance(skills, list) or not (
            1 <= len(skills) <= MAX_TASK_SKILLS
        ):
            diagnostics.append(
                make_diagnostic(
                    "SA",
                    "FAIL",
                    "SKILL-CARDINALITY",
                    f"tasks[{idx}].skills",
                    f"1 to {MAX_TASK_SKILLS} unique skill names",
                    str(skills),
                    "task violates skill cardinality bounds",
                )
            )
            continue

        op_count = 0
        doc_count = 0
        for skill_name in skills:
            record = winners.get(str(skill_name))
            if record is None:
                diagnostics.append(
                    make_diagnostic(
                        "SA",
                        "FAIL",
                        "SKILL-NOT-FOUND",
                        f"tasks[{idx}].skills:{skill_name}",
                        "exact fresh collector winner",
                        "not in operation/documentation inventory",
                        "assigned skill is missing or wrong class",
                    )
                )
                continue
            skill_class = str(record.get("class", ""))
            skill_path = Path(str(record.get("path", "")))
            if not skill_path.is_file():
                diagnostics.append(
                    make_diagnostic(
                        "SA",
                        "FAIL",
                        "SKILL-PATH-MISSING",
                        f"tasks[{idx}].skills:{skill_name}",
                        "readable SKILL.md",
                        str(skill_path),
                        "collector winner path does not exist",
                    )
                )
            else:
                fm, err = parse_frontmatter(
                    skill_path.read_text(encoding="utf-8")
                )
                if (
                    err
                    or not fm
                    or fm.get("name") != skill_name
                    or fm.get("class") != skill_class
                ):
                    actual_meta = (
                        err
                        or f"name={fm.get('name') if fm else None}, "
                        f"class={fm.get('class') if fm else None}"
                    )
                    diagnostics.append(
                        make_diagnostic(
                            "SA",
                            "FAIL",
                            "SKILL-METADATA-MISMATCH",
                            f"tasks[{idx}].skills:{skill_name}",
                            f"name={skill_name}, class={skill_class}",
                            actual_meta,
                            "SKILL.md metadata disagrees with collector",
                        )
                    )
            if skill_class == "operation":
                op_count += 1
            elif skill_class == "documentation":
                doc_count += 1
            else:
                diagnostics.append(
                    make_diagnostic(
                        "SA",
                        "FAIL",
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
                    "SA",
                    "FAIL",
                    "SKILL-COMPOSITION",
                    f"tasks[{idx}].skills",
                    f"1 operation owner + 0..{MAX_DOCUMENTATION_SKILLS} "
                    "documentation skills",
                    f"{op_count} operation, {doc_count} documentation",
                    "task violates single-operation ownership rule",
                )
            )

    return CheckResult(
        "Skill inventory reconciliation",
        rollup_status(d.status for d in diagnostics),
        diagnostics,
    )
