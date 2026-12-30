"""Pure unit tests for plan_audit runner orchestration and symlink safety."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from lib.plan_audit import (
    AuditInputError,
    AuditOutputBoundaryError,
    AuditStatus,
    CollectorResult,
    audit_plan,
)
from lib.skill_catalog import Skill, SkillClass
from lib.skill_metadata import SelectionProfile, SelectionTags, SkillRole
from lib.task_packets import render_markdown_text
from tests.fakes import FakeClock

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _build_valid_workspace(root: Path) -> tuple[Path, Path]:
    proposal_dir = root / ".proposals" / "1767000000000-demo"
    plan_dir = root / ".plans" / "1767000000000-demo"
    proposal_dir.mkdir(parents=True)
    plan_dir.mkdir(parents=True)

    (proposal_dir / "source.md").write_text("source\n", encoding="utf-8")
    (plan_dir / "source.md").write_text("source\n", encoding="utf-8")

    proposal_text = (
        "---\n"
        "title: Demo\n"
        "slug: demo\n"
        "created: 2026-12-30\n"
        "created-at: 1767000000000\n"
        "status: proposed\n"
        "readiness: decision-ready\n"
        "source-documents:\n"
        "  - source.md\n"
        "---\n\n"
        "# Demo\n\n"
        "## Table of Contents\n\n- A\n\n"
        "## Recommendation\n\nShip.\n\n"
        "## Technical Rationale\n\nClean.\n\n"
        "## Questions\n\n- Evidence Gap: None.\n\n"
        "## Options Considered\n\nOne.\n\n"
        "## Implementation Details\n\nDone.\n\n"
        "## Verification Criteria\n\nPass.\n\n"
        "## Sources\n\n- [source](source.md)\n"
    )
    (proposal_dir / "PROPOSAL.md").write_text(proposal_text, encoding="utf-8")
    (plan_dir / "PROPOSAL.md").write_text(proposal_text, encoding="utf-8")

    packet: dict[str, object] = {
        "summary": "Demo plan",
        "slug": "demo-plan",
        "planningContext": {
            "planningSkills": ["python-domain-planning"],
            "assumptions": ["Ready."],
            "sharedContracts": ["Stable."],
        },
        "tasks": [
            {
                "taskId": "task-1",
                "purpose": "Do work cleanly",
                "context": "Demo workspace.",
                "contracts": ["Stable."],
                "skills": ["demo-op"],
                "filesToRead": ["source.md"],
                "filesToWrite": ["out.py"],
                "dependencies": [],
                "executionInstructions": [{"step": 1, "action": "Write out.py."}],
                "verification": ["pytest"],
                "expectedOutput": "Wrote out.py.",
            }
        ],
    }
    (plan_dir / "tasks.json").write_text(json.dumps(packet), encoding="utf-8")
    (plan_dir / "tasks.md").write_text(render_markdown_text(packet), encoding="utf-8")
    return plan_dir, proposal_dir


def _fake_collector(project_root: Path) -> CollectorResult:
    _ = project_root
    skill = Skill(
        id="demo-op",
        name="demo-op",
        description="Demo op",
        selection=SelectionProfile(
            role=SkillRole.OWNER,
            tags=SelectionTags(actions=("work",)),
        ),
        class_=SkillClass.OPERATION,
        source="project",
        path="/virtual/demo-op/SKILL.md",
    )
    return CollectorResult(
        ok=True,
        command="fake",
        items=({"id": "demo-op", "class": "operation", "path": skill.path},),
        digest="aa" * 32,
        skills=(skill,),
    )


def test_audit_plan_pass_write_report_and_boundaries(tmp_path: Path) -> None:
    plan_dir, proposal_dir = _build_valid_workspace(tmp_path)
    clock = FakeClock(epoch_ms=1_767_000_000_000)

    # Read-only JSON-style run without output_path.
    result = audit_plan(
        plan_dir=plan_dir.relative_to(tmp_path),
        proposal_dir=proposal_dir.relative_to(tmp_path),
        workspace_root=tmp_path,
        collector=_fake_collector,
        clock=clock,
        write_report=False,
    )
    assert result.overall is AuditStatus.PASS
    assert result.output_path is None
    assert result.report_markdown is None
    assert result.timestamp == "2025-12-29T09:20:00Z"

    # Auto-named report written under .audit/.
    written = audit_plan(
        plan_dir=plan_dir,
        proposal_dir=proposal_dir,
        workspace_root=tmp_path,
        collector=_fake_collector,
        clock=clock,
        write_report=True,
    )
    assert written.overall is AuditStatus.PASS
    assert written.output_path is not None
    assert written.report_markdown is not None
    assert written.output_path.endswith(f"1767000000000-{plan_dir.name}.md")

    # Re-running with the same auto-named target fails exclusively (TOCTOU-free).
    with pytest.raises(AuditInputError, match="audit output already exists"):
        audit_plan(
            plan_dir=plan_dir,
            proposal_dir=proposal_dir,
            workspace_root=tmp_path,
            collector=_fake_collector,
            clock=clock,
            write_report=True,
        )

    # Explicit relative output_path under .audit/.
    explicit = audit_plan(
        plan_dir=plan_dir,
        proposal_dir=proposal_dir,
        output_path=tmp_path / ".audit" / "custom.md",
        workspace_root=tmp_path,
        collector=_fake_collector,
        clock=clock,
        write_report=True,
    )
    assert explicit.output_path == str((tmp_path / ".audit" / "custom.md").resolve())

    # Default clock and default collector branch (no injection).
    default_run = audit_plan(
        plan_dir=plan_dir,
        proposal_dir=proposal_dir,
        workspace_root=tmp_path,
        write_report=False,
    )
    assert default_run.audit_id.startswith("audit-")


def test_audit_plan_input_and_output_boundary_errors(tmp_path: Path) -> None:
    plan_dir, proposal_dir = _build_valid_workspace(tmp_path)

    with pytest.raises(AuditInputError, match="plan directory not found"):
        audit_plan(
            plan_dir=tmp_path / "missing-plan",
            proposal_dir=proposal_dir,
            workspace_root=tmp_path,
        )

    with pytest.raises(AuditInputError, match="proposal directory not found"):
        audit_plan(
            plan_dir=plan_dir,
            proposal_dir=tmp_path / "missing-proposal",
            workspace_root=tmp_path,
        )

    # Escape outside .audit/.
    with pytest.raises(AuditOutputBoundaryError, match="must resolve under"):
        audit_plan(
            plan_dir=plan_dir,
            proposal_dir=proposal_dir,
            output_path=tmp_path / "outside.md",
            workspace_root=tmp_path,
        )

    # Output inside audited plan tree (when plan lives inside .audit/).
    nested_plan = tmp_path / ".audit" / "plan-in-audit"
    nested_plan.mkdir(parents=True)
    with pytest.raises(AuditOutputBoundaryError, match="cannot lie inside"):
        audit_plan(
            plan_dir=nested_plan,
            proposal_dir=proposal_dir,
            output_path=nested_plan / "report.md",
            workspace_root=tmp_path,
        )


def test_audit_plan_symlink_loops_return_blocked_diagnostic(tmp_path: Path) -> None:
    plan_dir, proposal_dir = _build_valid_workspace(tmp_path)
    clock = FakeClock(epoch_ms=1_767_000_000_000)

    # Symlink loop on plan_dir produces structured BLOCKED AuditResult.
    loop_a = tmp_path / "loop_a"
    loop_b = tmp_path / "loop_b"
    loop_a.symlink_to(loop_b)
    loop_b.symlink_to(loop_a)

    blocked_input = audit_plan(
        plan_dir=loop_a,
        proposal_dir=proposal_dir,
        workspace_root=tmp_path,
        clock=clock,
    )
    assert blocked_input.overall is AuditStatus.BLOCKED
    assert blocked_input.integrity[0].criterion == "PATH-UNRESOLVABLE"

    # Symlink loop on output_path also produces structured BLOCKED AuditResult.
    blocked_output = audit_plan(
        plan_dir=plan_dir,
        proposal_dir=proposal_dir,
        output_path=loop_a,
        workspace_root=tmp_path,
        clock=clock,
    )
    assert blocked_output.overall is AuditStatus.BLOCKED
    assert blocked_output.integrity[0].criterion == "PATH-UNRESOLVABLE"
