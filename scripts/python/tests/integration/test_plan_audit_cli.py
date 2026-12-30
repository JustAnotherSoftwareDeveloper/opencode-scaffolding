"""Black-box Click CliRunner integration tests for plan-audit."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from cli.plan_audit import main
from lib.task_packets import render_markdown_text

if TYPE_CHECKING:
    from pathlib import Path

    from click.testing import CliRunner

pytestmark = pytest.mark.integration


def _create_workspace(root: Path) -> tuple[Path, Path]:
    skill_dir = root / ".opencode" / "skills" / "demo-op"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: demo-op\n"
        "description: Demo op.\n"
        "selection:\n"
        "  role: owner\n"
        "  tags:\n"
        "    actions: [work]\n"
        "class: operation\n"
        "---\n\n1. Work.\n",
        encoding="utf-8",
    )

    proposal_dir = root / ".proposals" / "1767000000000-demo"
    plan_dir = root / ".plans" / "1767000000000-demo"
    proposal_dir.mkdir(parents=True)
    plan_dir.mkdir(parents=True)

    (proposal_dir / "source.md").write_text("evidence\n", encoding="utf-8")
    (plan_dir / "source.md").write_text("evidence\n", encoding="utf-8")

    proposal = (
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
        "## Options Considered\n\nA.\n\n"
        "## Implementation Details\n\nDetails.\n\n"
        "## Verification Criteria\n\nTests.\n\n"
        "## Sources\n\n- [source](source.md)\n"
    )
    (proposal_dir / "PROPOSAL.md").write_text(proposal, encoding="utf-8")
    (plan_dir / "PROPOSAL.md").write_text(proposal, encoding="utf-8")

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
                "purpose": "Do work\ncleanly",
                "context": "Demo workspace.",
                "contracts": ["Stable."],
                "skills": ["demo-op"],
                "filesToRead": ["source.md"],
                "filesToWrite": ["out.py"],
                "dependencies": [],
                "executionInstructions": [{"step": 1, "action": "Create out.py."}],
                "verification": ["pytest"],
                "expectedOutput": "Created out.py.",
            }
        ],
    }
    (plan_dir / "tasks.json").write_text(json.dumps(packet), encoding="utf-8")
    (plan_dir / "tasks.md").write_text(render_markdown_text(packet), encoding="utf-8")
    return plan_dir, proposal_dir


def test_plan_audit_cli_help_and_json_pass(
    runner: CliRunner,
    tmp_path: Path,
) -> None:
    help_res = runner.invoke(main, ["-h"])
    assert help_res.exit_code == 0
    assert "--plan-dir" in help_res.stdout

    plan_dir, proposal_dir = _create_workspace(tmp_path)
    res = runner.invoke(
        main,
        [
            "--plan-dir",
            str(plan_dir),
            "--proposal-dir",
            str(proposal_dir),
            "--workspace-root",
            str(tmp_path),
            "--json",
        ],
    )
    assert res.exit_code == 0
    assert res.stderr == ""
    payload = json.loads(res.stdout)
    assert payload["overall"] == "PASS"
    assert payload["output_path"] is None


def test_plan_audit_cli_writes_report_and_rejects_escape(
    runner: CliRunner,
    tmp_path: Path,
) -> None:
    plan_dir, proposal_dir = _create_workspace(tmp_path)
    out_file = tmp_path / ".audit" / "cli-report.md"

    res = runner.invoke(
        main,
        [
            "--plan-dir",
            str(plan_dir),
            "--proposal-dir",
            str(proposal_dir),
            "--workspace-root",
            str(tmp_path),
            "--output",
            str(out_file),
        ],
    )
    assert res.exit_code == 0
    assert res.stdout.strip() == str(out_file.resolve())
    assert out_file.is_file()

    bad = runner.invoke(
        main,
        [
            "--plan-dir",
            str(plan_dir),
            "--proposal-dir",
            str(proposal_dir),
            "--workspace-root",
            str(tmp_path),
            "--output",
            str(tmp_path / "escape.md"),
        ],
    )
    assert bad.exit_code == 2
    assert "Error:" in bad.stderr
