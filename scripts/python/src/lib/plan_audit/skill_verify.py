"""On-disk SKILL.md verification and winner-map helpers for skill checks."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from lib.fs import FileReadError, read_utf8_text
from lib.markdown import FrontmatterError, parse_frontmatter

from .diagnostics import make_diagnostic
from .models import CheckFamily, FindingStatus

if TYPE_CHECKING:
    from collections.abc import Mapping

    from lib.skill_catalog import Skill

    from .models import AuditDiagnostic, CollectorResult


def verify_on_disk_skill(
    skill_name: str,
    skill_class: str,
    raw_path: str,
    task_idx: int,
    diagnostics: list[AuditDiagnostic],
) -> None:
    """Verify a collector winner's SKILL.md exists and matches name and class.

    Args:
        skill_name: Assigned skill identifier or name.
        skill_class: Expected skill class string from the collector record.
        raw_path: Candidate SKILL.md path string from the collector record.
        task_idx: Zero-based task index for diagnostic locations.
        diagnostics: Mutable list receiving any emitted failure diagnostics.
    """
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


def build_winner_maps(
    collector: CollectorResult,
) -> tuple[dict[str, Skill], dict[str, Mapping[str, object]]]:
    """Index collector winners by typed Skill records and raw wire records.

    Args:
        collector: Fresh CollectorResult from discovery or an injected fake.

    Returns:
        Tuple of `(typed_winners, item_winners)` keyed by skill ID or name.
    """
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
    return typed_winners, item_winners


def resolve_skill_class(
    skill_name: str,
    task_idx: int,
    typed_winners: Mapping[str, Skill],
    item_winners: Mapping[str, Mapping[str, object]],
    diagnostics: list[AuditDiagnostic],
) -> str | None:
    """Resolve and verify the effective class of an assigned task skill.

    Args:
        skill_name: Assigned skill identifier or name.
        task_idx: Zero-based task index for diagnostic locations.
        typed_winners: Map of typed Skill winners from in-process discovery.
        item_winners: Map of serialized wire winners from the collector result.
        diagnostics: Mutable list receiving any emitted failure diagnostics.

    Returns:
        Effective skill class string when found, or None if missing.
    """
    typed_skill = typed_winners.get(skill_name)
    record = item_winners.get(skill_name)
    if (
        typed_skill is not None
        and typed_skill.class_ is not None
        and typed_skill.selection is not None
    ):
        # Trust in-process parsed Skill records that already carry verified
        # class and selection metadata without re-reading SKILL.md.
        return typed_skill.class_.value
    if typed_skill is not None:
        skill_class = typed_skill.class_.value if typed_skill.class_ is not None else ""
        verify_on_disk_skill(
            skill_name, skill_class, typed_skill.path, task_idx, diagnostics
        )
        return skill_class
    if record is not None:
        skill_class = str(record.get("class", ""))
        raw_path = str(record.get("path", ""))
        verify_on_disk_skill(skill_name, skill_class, raw_path, task_idx, diagnostics)
        return skill_class
    diagnostics.append(
        make_diagnostic(
            CheckFamily.SKILL_ASSIGNMENT,
            FindingStatus.FAIL,
            "SKILL-NOT-FOUND",
            f"tasks[{task_idx}].skills:{skill_name}",
            "exact fresh collector winner",
            "not in operation/documentation inventory",
            "assigned skill is missing or wrong class",
        )
    )
    return None
