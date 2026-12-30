"""Unit tests for plan_audit skill-assignment and fresh collector checks."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from lib.plan_audit import (
    AuditStatus,
    CollectorResult,
    check_skills,
    run_fresh_collector,
)
from lib.skill_catalog import CatalogDiscoveryError, Skill, SkillClass
from lib.skill_metadata import SelectionProfile, SelectionTags, SkillRole
from lib.task_packets import PlanningContext, TaskItem, TaskPacket

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from lib.skill_catalog import CollectionOutput

pytestmark = pytest.mark.unit


def _make_packet(*skill_lists: tuple[str, ...]) -> TaskPacket:
    tasks = tuple(
        TaskItem(
            task_id=f"task-{idx}",
            purpose="Do work",
            context="Test",
            contracts=(),
            files_to_read=(),
            files_to_write=(),
            skills=skills,
            execution_instructions=(),
            verification=(),
            expected_output="Done",
            dependencies=(),
        )
        for idx, skills in enumerate(skill_lists, start=1)
    )
    return TaskPacket(
        summary="Test packet",
        slug="test-packet",
        planning_context=PlanningContext(
            planning_skills=(),
            assumptions=(),
            shared_contracts=(),
        ),
        tasks=tasks,
    )


def test_run_fresh_collector_success_and_error(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    skill_dir = project / ".opencode" / "skills" / "demo-op"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: demo-op\n"
        "description: Demo operation skill.\n"
        "selection:\n"
        "  role: owner\n"
        "  tags:\n"
        "    actions: [demo]\n"
        "class: operation\n"
        "---\n\n1. Run demo.\n",
        encoding="utf-8",
    )
    empty_cfg = tmp_path / "empty-cfg"
    empty_cfg.mkdir()

    ok_res = run_fresh_collector(
        project,
        config_dir=empty_cfg,
        home_dir=empty_cfg,
        system_dir=empty_cfg,
    )
    assert ok_res.ok is True
    assert len(ok_res.skills) == 1
    assert ok_res.digest

    def _boom(
        *,
        project_root: Path | None = None,
        config_dir: Path | None = None,
        home_dir: Path | None = None,
        system_dir: Path | None = None,
        class_filters: Sequence[str | SkillClass] = (),
    ) -> CollectionOutput:
        _ = (project_root, config_dir, home_dir, system_dir, class_filters)
        raise CatalogDiscoveryError("collector exploded")

    fail_res = run_fresh_collector(project, collect_fn=_boom)
    assert fail_res.ok is False
    assert "collector exploded" in fail_res.stderr


def test_check_skills_all_branches(tmp_path: Path) -> None:
    # Collector failed.
    failed = check_skills(
        _make_packet(), CollectorResult(ok=False, command="cmd", stderr="boom")
    )
    assert failed.status is AuditStatus.BLOCKED
    assert failed.diagnostics[0].criterion == "COLLECTOR-FAILED"

    # Packet unavailable.
    no_pkt = check_skills(None, CollectorResult(ok=True, command="cmd"))
    assert no_pkt.status is AuditStatus.BLOCKED
    assert no_pkt.diagnostics[0].criterion == "PACKET-UNAVAILABLE"

    # Create real on-disk skills for verification branches.
    good_doc = tmp_path / "good-doc" / "SKILL.md"
    good_doc.parent.mkdir()
    good_doc.write_text(
        "---\nname: good-doc\nclass: documentation\n---\nBody\n", encoding="utf-8"
    )
    mismatch_doc = tmp_path / "mismatch-doc" / "SKILL.md"
    mismatch_doc.parent.mkdir()
    mismatch_doc.write_text(
        "---\nname: wrong-name\nclass: documentation\n---\nBody\n", encoding="utf-8"
    )
    no_fm_doc = tmp_path / "no-fm" / "SKILL.md"
    no_fm_doc.parent.mkdir()
    no_fm_doc.write_text("# No frontmatter\n", encoding="utf-8")
    bad_bytes = tmp_path / "bad-bytes" / "SKILL.md"
    bad_bytes.parent.mkdir()
    bad_bytes.write_bytes(b"\xff\xfe")
    planning_skill = tmp_path / "plan-only" / "SKILL.md"
    planning_skill.parent.mkdir()
    planning_skill.write_text(
        "---\nname: plan-only\nclass: planning\n---\nBody\n", encoding="utf-8"
    )

    typed_op = Skill(
        id="typed-op",
        name="typed-op",
        description="Typed op",
        selection=SelectionProfile(
            role=SkillRole.OWNER,
            tags=SelectionTags(actions=("run",)),
        ),
        class_=SkillClass.OPERATION,
        source="project",
        path=str(tmp_path / "nonexistent-trusted.md"),
    )
    unverified_typed = Skill(
        id="unverified-typed",
        name="unverified-typed",
        description="External",
        selection=None,
        class_=SkillClass.DOCUMENTATION,
        source="project",
        path=str(good_doc),
    )
    nameless_skill = Skill(
        id="",
        name="",
        description="Blank",
        selection=None,
        class_=None,
        source="project",
        path="",
    )

    collector = CollectorResult(
        ok=True,
        command="cmd",
        skills=(typed_op, unverified_typed, nameless_skill),
        items=(
            {"id": "", "name": ""},
            {"id": "missing-path", "class": "documentation", "path": ""},
            {"id": "mismatch-doc", "class": "documentation", "path": str(mismatch_doc)},
            {"id": "no-fm", "class": "documentation", "path": str(no_fm_doc)},
            {"id": "bad-bytes", "class": "documentation", "path": str(bad_bytes)},
            {"id": "plan-only", "class": "planning", "path": str(planning_skill)},
        ),
    )

    # Empty tasks packet passes cleanly.
    assert check_skills(_make_packet(), collector).status is AuditStatus.PASS

    packet = _make_packet(
        (),
        ("typed-op", "unverified-typed"),
        ("typed-op", "typed-op", "ghost", "plan-only"),
        ("missing-path", "mismatch-doc", "no-fm", "bad-bytes"),
    )
    res = check_skills(packet, collector)
    criteria = {d.criterion for d in res.diagnostics}
    assert "SKILL-CARDINALITY" in criteria
    assert "SKILL-DUPLICATE" in criteria
    assert "SKILL-NOT-FOUND" in criteria
    assert "SKILL-CLASS-INVALID" in criteria
    assert "SKILL-PATH-MISSING" in criteria
    assert "SKILL-METADATA-MISMATCH" in criteria
    assert "SKILL-COMPOSITION" in criteria
