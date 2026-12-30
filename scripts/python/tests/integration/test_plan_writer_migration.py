"""Regression tests for plan-writer layout, CLI contracts, and callers."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tests.helpers import REPO_ROOT

pytestmark = pytest.mark.integration

ROOT = REPO_ROOT
SKILLS = ROOT / "skills"
TARGET = SKILLS / "plan-writer"
SOURCE = SKILLS / "plan"


def _text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_plan_writer_workspace_layout_has_focused_references() -> None:
    """Verify plan-writer keeps clean, focused reference files."""
    expected = {
        "SKILL.md",
        "reference/workspace-contract.md",
        "reference/task-authoring.md",
        "reference/correction-workflow.md",
        "reference/scripts.md",
    }
    actual = {
        path.relative_to(TARGET).as_posix()
        for path in TARGET.rglob("*")
        if path.is_file()
    }

    assert actual == expected
    assert TARGET.is_dir()
    assert not TARGET.is_symlink()
    assert not SOURCE.exists()


def test_collector_has_one_plan_writer_operation_and_no_plan_identity() -> None:
    """Verify collection exposes plan-writer, not the retired identity."""
    result = subprocess.run(
        [
            "uv",
            "run",
            "--project",
            str(ROOT / "scripts/python"),
            "collect-skills",
            "--class",
            "operation",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    records = json.loads(result.stdout)
    matches = [record for record in records if record.get("name") == "plan-writer"]

    assert len(matches) == 1
    assert matches[0]["class"] == "operation"
    assert Path(matches[0]["path"]).resolve() == (TARGET / "SKILL.md").resolve()
    assert all(record.get("name") != "plan" for record in records)


def test_plan_writer_uses_task_contract_and_reformed_schema() -> None:
    """Verify plan-writer aligns with schemas/task-packet.schema.json."""
    workflow = _text("skills/plan-writer/SKILL.md")
    scripts = _text("skills/plan-writer/reference/scripts.md")

    assert "name: plan-writer" in workflow
    assert "class: operation" in workflow
    assert "schemas/task-packet.schema.json" in workflow
    assert "task-contract -> reference/slicing-and-granularity.md" in workflow
    assert "task-contract -> reference/skill-assignment.md" in workflow
    assert "boundaryReview" not in workflow
    assert "decision-owner" not in workflow

    assert '--output-file "$PLAN_DIR/tasks.json"' in scripts
    assert '--state-file "$PLAN_DIR/tasks.json"' in scripts
    assert '--input "$PLAN_DIR/tasks.json"' in scripts
    assert '--output "$PLAN_DIR/tasks.md"' in scripts
    assert "--overwrite" in scripts


def test_bounded_correction_stays_in_place_without_audit_prerequisite() -> None:
    """Verify in-place correction edits only tasks.json and tasks.md."""
    workflow = _text("skills/plan-writer/SKILL.md")
    correction = _text("skills/plan-writer/reference/correction-workflow.md")

    assert "## In-Place Correction" in workflow
    assert "without** `--auto-fix`" in workflow
    assert "render-task-markdown --overwrite" in workflow
    assert "No audit prerequisite" in workflow
    assert (
        "Only `$PLAN_DIR/tasks.json` and its regenerated `$PLAN_DIR/tasks.md`"
        in correction
    )
    assert "Never modify copied sources" in correction


def test_documented_state_file_validator_form_executes(tmp_path: Path) -> None:
    """Verify the documented state-file validator command succeeds."""
    packet = {
        "summary": "validator command fixture",
        "slug": "validator-command-fixture",
        "planningContext": {
            "planningSkills": ["planning-pipeline-architecture"],
            "assumptions": [],
            "sharedContracts": [],
        },
        "tasks": [
            {
                "taskId": "validator-command",
                "purpose": "Validate one task packet.",
                "context": "Fixture validating the shared task-packet schema.",
                "contracts": [],
                "filesToRead": [],
                "filesToWrite": [],
                "skills": ["generic-analysis"],
                "executionInstructions": [
                    {"step": 1, "action": "Validate the packet."}
                ],
                "verification": ["The documented validator command succeeds."],
                "expectedOutput": "One validated task packet.",
                "dependencies": [],
            }
        ],
    }
    state_file = tmp_path / "tasks.json"
    state_file.write_text(json.dumps(packet), encoding="utf-8")

    result = subprocess.run(
        [
            "uv",
            "run",
            "--project",
            str(ROOT / "scripts/python"),
            "validate-task-structure",
            "--state-file",
            str(state_file),
            "--schema",
            str(ROOT / "schemas/task-packet.schema.json"),
            "--auto-fix",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr


def test_active_callers_and_fixtures_reference_plan_writer() -> None:
    """Verify planner, README, task-contract, and pipeline use plan-writer."""
    planner = _text("agents/planner.md")
    assert "`plan-writer`" in planner
    assert "`plan-audit`" in planner
    assert "`tasks.json`" in planner
    assert "`tasks.md`" in planner

    index = _text("skills/README.md")
    assert "[plan-writing]: ./plan-writer/SKILL.md" in index
    assert "supports: [breakdown-tasks, plan-writer, plan-audit]" in _text(
        "skills/task-contract/SKILL.md"
    )

    for relative in (
        "skills/planning-pipeline-architecture/SKILL.md",
        "skills/planning-pipeline-architecture/reference/stage-boundaries.md",
        "skills/planning-pipeline-architecture/reference/audit-and-correction-lifecycle.md",
    ):
        text = _text(relative)
        assert "plan-writer" in text
        assert "`plan`" not in text

    for relative in (
        "scripts/python/test-data/semantic-selection-cases.json",
        "scripts/python/test-data/task-contract-selection-cases.json",
    ):
        data = json.loads(_text(relative))
        inventory = data["inventory"]
        assert any(
            item["name"] == "plan-writer"
            and item["path"] == "skills/plan-writer/SKILL.md"
            for item in inventory
        )
        assert all(item["name"] != "plan" for item in inventory)
