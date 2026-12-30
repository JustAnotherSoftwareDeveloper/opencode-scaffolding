"""Unit tests for plan_audit task-structure, DAG, and tasks.md parity checks."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from lib.plan_audit import (
    AuditStatus,
    bounded_path_matches,
    check_tasks,
)
from lib.task_packets import render_markdown_text

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _sample_packet(
    *, tasks: list[dict[str, object]] | None = None
) -> dict[str, object]:
    default_tasks: list[dict[str, object]] = [
        {
            "taskId": "task-1",
            "purpose": "Build core\nwith \\ escape",
            "context": "Local repo facts.",
            "contracts": ["Exit 0 on pass."],
            "skills": ["op-owner", "doc-guide"],
            "filesToRead": ["src/in.py"],
            "filesToWrite": ["src/out.py"],
            "dependencies": [],
            "executionInstructions": [{"step": 1, "action": "Create src/out.py."}],
            "verification": ["pytest tests/test_out.py"],
            "expectedOutput": "Created src/out.py.",
        },
        {
            "taskId": "task-2",
            "purpose": "Verify output",
            "context": "Local repo facts.",
            "contracts": ["Exit 0 on pass."],
            "skills": ["op-owner"],
            "filesToRead": ["src/**/*.py"],
            "filesToWrite": ["tests/test_out.py"],
            "dependencies": [{"taskId": "task-1", "handoff": "reads core"}],
            "executionInstructions": [{"step": 1, "action": "Test src/out.py."}],
            "verification": ["pytest tests/test_out.py"],
            "expectedOutput": "Tests pass.",
        },
    ]
    return {
        "summary": "Sample task packet",
        "slug": "sample-plan",
        "planningContext": {
            "planningSkills": ["python-domain-planning"],
            "assumptions": ["Local python env works."],
            "sharedContracts": ["Exit 0 on pass."],
        },
        "tasks": default_tasks if tasks is None else tasks,
    }


def test_bounded_path_matches_bug4_glob_semantics() -> None:
    assert bounded_path_matches("", "src/a.py") is False
    assert bounded_path_matches("src/a.py", "") is False
    assert bounded_path_matches("./src/a.py", "`src\\a.py`") is True
    assert bounded_path_matches("src/a.py", "src/b.py") is False
    assert bounded_path_matches("src/*.py", "src/a.py") is True
    assert bounded_path_matches("src/*.py", "src/nested/a.py") is False
    # BUG-4 regression: ** preserves suffix matching.
    assert bounded_path_matches("src/**/*.py", "src/a/b.py") is True
    assert bounded_path_matches("src/**/*.py", "src/b.py") is True
    assert bounded_path_matches("src/**/*.py", "src/README.md") is False
    assert bounded_path_matches("**/test_*.py", "a/b/test_x.py") is True


def test_check_tasks_valid_and_bug2_multiline_purpose(tmp_path: Path) -> None:
    plan_dir = tmp_path / "plan"
    plan_dir.mkdir()
    packet = _sample_packet()
    (plan_dir / "tasks.json").write_text(json.dumps(packet), encoding="utf-8")
    (plan_dir / "tasks.md").write_text(render_markdown_text(packet), encoding="utf-8")

    result, loaded = check_tasks(plan_dir)
    assert result.status is AuditStatus.PASS
    assert result.diagnostics == ()
    assert loaded is not None
    assert loaded.slug == "sample-plan"


def test_check_tasks_missing_unreadable_schema_and_graph_errors(tmp_path: Path) -> None:
    plan_dir = tmp_path / "plan"
    plan_dir.mkdir()

    # Missing tasks.json.
    missing, pkt = check_tasks(plan_dir)
    assert missing.status is AuditStatus.BLOCKED
    assert missing.diagnostics[0].criterion == "TASKS-JSON-MISSING"
    assert pkt is None

    # Non-UTF-8 / invalid JSON (BUG-5).
    (plan_dir / "tasks.json").write_bytes(b"\xff\xfeinvalid")
    bad_utf8, pkt = check_tasks(plan_dir)
    assert bad_utf8.status is AuditStatus.FAIL
    assert bad_utf8.diagnostics[0].criterion == "TASKS-JSON-PARSE"
    assert pkt is None

    # Valid JSON array (non-mapping root) + schema unavailable via non-repo path.
    (plan_dir / "tasks.json").write_text("[]", encoding="utf-8")
    bad_schema, pkt = check_tasks(plan_dir, repo_root=tmp_path)
    assert bad_schema.status is AuditStatus.BLOCKED
    assert bad_schema.diagnostics[0].criterion == "SCHEMA-UNAVAILABLE"
    assert pkt is None

    # Graph criteria: duplicate ID, invalid dep, cycle, write-target conflict,
    # predecessor-read warning, non-mapping entries, null lists (BUG-6).
    broken_packet: dict[str, object] = {
        "name": "bad",
        "description": "bad",
        "tasks": [
            "not-a-dict",
            {
                "taskId": "dup",
                "title": "A",
                "purpose": "A",
                "skills": ["op"],
                "filesToRead": None,
                "filesToWrite": ["shared.py"],
                "dependencies": [
                    "bad-dep",
                    {"reason": "missing-task-id"},
                    {"taskId": "dup", "reason": "self"},
                    {"taskId": "ghost", "reason": "missing"},
                    {"taskId": "cyc-a", "reason": "cycle"},
                ],
                "executionInstructions": [{"step": 1, "action": "x"}],
                "expectedOutput": "x",
            },
            {
                "taskId": "dup",
                "title": "B",
                "purpose": "B",
                "skills": ["op"],
                "filesToRead": ["other.py"],
                "filesToWrite": ["shared.py"],
                "dependencies": "not-a-list",
                "executionInstructions": [{"step": 1, "action": "x"}],
                "expectedOutput": "x",
            },
            {
                "taskId": "cyc-a",
                "title": "C",
                "purpose": "C",
                "skills": ["op"],
                "filesToRead": ["unrelated.py"],
                "filesToWrite": ["c.py"],
                "dependencies": [{"taskId": "cyc-b", "reason": "cycle"}],
                "executionInstructions": [{"step": 1, "action": "x"}],
                "expectedOutput": "x",
            },
            {
                "taskId": "cyc-b",
                "title": "D",
                "purpose": "D",
                "skills": ["op"],
                "filesToRead": ["unrelated.py"],
                "filesToWrite": [],
                "dependencies": [{"taskId": "cyc-a", "reason": "cycle"}],
                "executionInstructions": [{"step": 1, "action": "x"}],
                "expectedOutput": "x",
            },
            {
                "taskId": "",
                "purpose": "",
                "filesToRead": [],
                "filesToWrite": [],
                "dependencies": [{"taskId": "cyc-b", "handoff": "no pred writes"}],
            },
        ],
    }
    (plan_dir / "tasks.json").write_text(json.dumps(broken_packet), encoding="utf-8")
    (plan_dir / "tasks.md").write_text("# Plan\n\n## Task 1 — dup\n", encoding="utf-8")
    broken_result, coerced = check_tasks(plan_dir)
    assert coerced is not None
    criteria = {d.criterion for d in broken_result.diagnostics}
    assert "DUPLICATE-TASK-ID" in criteria
    assert "INVALID-DEPENDENCY" in criteria
    assert "DEPENDENCY-CYCLE" in criteria
    assert "WRITE-TARGET-CONFLICT" in criteria
    assert "PREDECESSOR-READ-MISSING" in criteria
    assert "SCHEMA-VIOLATION" in criteria


def test_check_tasks_md_parity_unreadable_drift_order_and_purpose(
    tmp_path: Path,
) -> None:
    plan_dir = tmp_path / "plan"
    plan_dir.mkdir()
    packet = _sample_packet()
    (plan_dir / "tasks.json").write_text(json.dumps(packet), encoding="utf-8")

    # Non-UTF-8 tasks.md (BUG-5).
    (plan_dir / "tasks.md").write_bytes(b"\xff\xfe")
    res_bad, _ = check_tasks(plan_dir)
    assert "TASKS-MD-UNREADABLE" in {d.criterion for d in res_bad.diagnostics}

    # Out-of-order headings + missing purpose + non-task H2.
    (plan_dir / "tasks.md").write_text(
        "# Plan\n\n## Overview\n\n## Task 2 — task-2\n\n## Task 1 — task-1\n",
        encoding="utf-8",
    )
    res_order, _ = check_tasks(plan_dir)
    criteria = {d.criterion for d in res_order.diagnostics}
    assert "TASKS-MD-ORDER" in criteria
    assert "TASKS-MD-PURPOSE-DRIFT" in criteria

    # Missing task heading.
    (plan_dir / "tasks.md").write_text(
        "# Plan\n\n## Task 1 — task-1\n", encoding="utf-8"
    )
    res_missing, _ = check_tasks(plan_dir)
    assert "TASKS-MD-DRIFT" in {d.criterion for d in res_missing.diagnostics}

    # Absent tasks.md returns early, and schema-valid packet with duplicate taskId
    # deduplicates graph errors already emitted by validate().
    (plan_dir / "tasks.md").unlink()
    one_task: dict[str, object] = {
        "taskId": "task-1",
        "purpose": "Build core",
        "context": "Local repo facts.",
        "contracts": ["Exit 0 on pass."],
        "skills": ["op-owner"],
        "filesToRead": ["src/in.py"],
        "filesToWrite": ["src/out.py"],
        "dependencies": [],
        "executionInstructions": [{"step": 1, "action": "Create src/out.py."}],
        "verification": ["pytest tests/test_out.py"],
        "expectedOutput": "Created src/out.py.",
    }
    dup_valid = _sample_packet(tasks=[one_task, dict(one_task)])
    (plan_dir / "tasks.json").write_text(json.dumps(dup_valid), encoding="utf-8")
    res_dedup, _ = check_tasks(plan_dir)
    dedup_criteria = [d.criterion for d in res_dedup.diagnostics]
    assert "DUPLICATE-TASK-ID" in dedup_criteria
    assert "SCHEMA-VIOLATION" not in dedup_criteria
