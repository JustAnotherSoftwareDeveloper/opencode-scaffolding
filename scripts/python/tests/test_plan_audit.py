"""CLI integration tests for plan-audit."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from cli.plan_audit import main
from lib.plan_audit import (
    COLLECTOR_COMMAND,
    CollectorResult,
)
from lib.plan_audit import runner as audit_runner
from lib.shared.files import sha256_json

pytestmark = pytest.mark.integration


def _valid_proposal() -> str:
    return (
        "---\n"
        'title: "Add Cache Store"\n'
        'slug: "add-cache-store"\n'
        'created: "1700000000000"\n'
        'created-at: "2026-12-14T18:00:00Z"\n'
        "status: accepted\n"
        "readiness: decision-ready\n"
        "source-documents:\n"
        '  - "analysis/context.md"\n'
        "---\n\n"
        "# Add Cache Store\n\n"
        "## Table of Contents\n\n"
        "- [Recommendation](#recommendation)\n\n"
        "## Recommendation\n\nUse SQLite.\n\n"
        "## Technical Rationale\n\nZero external dependencies.\n\n"
        "## Questions\n\n- Evidence Gap: None.\n\n"
        "## Options Considered\n\n### SQLite\n\n- Selected.\n\n"
        "## Implementation Details\n\n### `src/cache.py`\n\nAdd CacheStore.\n\n"
        "## Verification Criteria\n\n- pytest passes.\n\n"
        "## Sources\n\n- [Context](./analysis/context.md)\n"
    )


def _valid_packet(skills: list[str] | None = None) -> dict[str, Any]:
    return {
        "summary": "Implement SQLite cache store per accepted proposal.",
        "slug": "add-cache-store",
        "planningContext": {
            "planningSkills": ["planning-pipeline-architecture"],
            "assumptions": [],
            "sharedContracts": ["CacheStore API in src/cache.py"],
        },
        "tasks": [
            {
                "taskId": "implement-cache",
                "purpose": "Implement SQLite CacheStore with unit tests.",
                "context": "Proposal-derived: use SQLite with zero deps.",
                "contracts": ["CacheStore.get(key) -> str | None"],
                "filesToRead": ["analysis/context.md"],
                "filesToWrite": ["src/cache.py"],
                "skills": skills or ["generic-executor"],
                "executionInstructions": [
                    {"step": 1, "action": "Create src/cache.py."}
                ],
                "verification": ["pytest tests/test_cache.py -q passes"],
                "expectedOutput": "Summary of CacheStore implementation.",
                "dependencies": [],
            }
        ],
    }


def _setup_workspace(
    tmp_path: Path, *, skills: list[str] | None = None
) -> tuple[Path, Path]:
    prop_dir = tmp_path / ".proposals" / "1700000000000-add-cache-store"
    (prop_dir / "analysis").mkdir(parents=True)
    (prop_dir / "analysis" / "context.md").write_text("# Context\n")
    (prop_dir / "PROPOSAL.md").write_text(_valid_proposal(), encoding="utf-8")

    plan_dir = tmp_path / ".plans" / "1700000000001-add-cache-store"
    (plan_dir / "analysis").mkdir(parents=True)
    (plan_dir / "analysis" / "context.md").write_text("# Context\n")
    packet = _valid_packet(skills=skills)
    (plan_dir / "tasks.json").write_text(json.dumps(packet, indent=2))
    (plan_dir / "tasks.md").write_text(
        "## Task 1 — implement-cache\n\n"
        "Purpose: Implement SQLite CacheStore with unit tests.\n"
    )
    return plan_dir, prop_dir


def _fake_collector(tmp_path: Path, *, ok: bool = True) -> Any:
    skill_path = tmp_path / "fake-skills" / "generic-executor" / "SKILL.md"
    skill_path.parent.mkdir(parents=True, exist_ok=True)
    skill_path.write_text(
        "---\nname: generic-executor\nclass: operation\n---\n# Body\n"
    )
    items = [
        {
            "name": "generic-executor",
            "class": "operation",
            "path": str(skill_path),
        }
    ]

    def _run(_root: Path) -> CollectorResult:
        if not ok:
            return CollectorResult(
                ok=False,
                command=COLLECTOR_COMMAND,
                items=[],
                digest="",
                stderr="collector unavailable",
            )
        return CollectorResult(
            ok=True,
            command=COLLECTOR_COMMAND,
            items=items,
            digest=sha256_json(items),
        )

    return _run


def test_cli_json_mode_exits_0_and_stays_read_only(
    runner: CliRunner,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Emit structured JSON on stdout and avoid creating .audit/ in --json."""
    plan_dir, prop_dir = _setup_workspace(tmp_path)
    monkeypatch.setattr(
        audit_runner, "run_fresh_collector", _fake_collector(tmp_path)
    )

    result = runner.invoke(
        main,
        [
            "--plan-dir",
            str(plan_dir),
            "--proposal-dir",
            str(prop_dir),
            "--workspace-root",
            str(tmp_path),
            "--json",
        ],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["overall"] == "PASS"
    assert not (tmp_path / ".audit").exists()


def test_cli_writes_report_and_returns_expected_exit_codes(
    runner: CliRunner,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Return 0 on PASS report write, 1 on FAIL, and 2 on BLOCKED/bad input."""
    plan_dir, prop_dir = _setup_workspace(tmp_path)
    out_file = tmp_path / ".audit" / "report.md"
    monkeypatch.setattr(
        audit_runner, "run_fresh_collector", _fake_collector(tmp_path)
    )

    ok_res = runner.invoke(
        main,
        [
            "--plan-dir",
            str(plan_dir),
            "--proposal-dir",
            str(prop_dir),
            "--workspace-root",
            str(tmp_path),
            "--output",
            str(out_file),
        ],
    )
    assert ok_res.exit_code == 0
    assert out_file.is_file()
    assert str(out_file) in ok_res.stdout

    # Repeating to the same output path rejects overwrite with exit 2.
    dup_res = runner.invoke(
        main,
        [
            "--plan-dir",
            str(plan_dir),
            "--proposal-dir",
            str(prop_dir),
            "--workspace-root",
            str(tmp_path),
            "--output",
            str(out_file),
        ],
    )
    assert dup_res.exit_code == 2
    assert "Error:" in dup_res.stderr

    # Failing collector yields BLOCKED -> exit 2.
    monkeypatch.setattr(
        audit_runner,
        "run_fresh_collector",
        _fake_collector(tmp_path, ok=False),
    )
    blocked_res = runner.invoke(
        main,
        [
            "--plan-dir",
            str(plan_dir),
            "--proposal-dir",
            str(prop_dir),
            "--workspace-root",
            str(tmp_path),
            "--json",
        ],
    )
    assert blocked_res.exit_code == 2

    # Unknown skill yields FAIL -> exit 1.
    bad_plan, bad_prop = _setup_workspace(
        tmp_path / "fail-case", skills=["missing-skill"]
    )
    monkeypatch.setattr(
        audit_runner, "run_fresh_collector", _fake_collector(tmp_path)
    )
    fail_res = runner.invoke(
        main,
        [
            "--plan-dir",
            str(bad_plan),
            "--proposal-dir",
            str(bad_prop),
            "--workspace-root",
            str(tmp_path / "fail-case"),
            "--json",
        ],
    )
    assert fail_res.exit_code == 1
