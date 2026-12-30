"""Integration tests for the task-packet CLI workflow across all three entry points."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, cast

import pytest

from cli import init_task_packet, render_task_markdown, validate_task_structure
from cli.runtime import ExitCode
from lib.task_packets import default_repo_root

if TYPE_CHECKING:
    from click.testing import CliRunner

pytestmark = pytest.mark.integration


def _schema_path() -> Path:
    return default_repo_root() / "schemas" / "task-packet.schema.json"


def _workflow_packet(
    *,
    slug: str = "end-to-end-plan",
    purpose: str = "Deliver slice\\1\nwith multiline purpose",
    skills: list[str] | None = None,
) -> dict[str, object]:
    return {
        "summary": "Multi-step task-packet integration workflow.",
        "slug": slug,
        "planningContext": {
            "planningSkills": ["python-domain-planning"],
            "assumptions": ["Workspaces are isolated under tmp_path"],
            "sharedContracts": ["JSON state files remain canonical"],
        },
        "tasks": [
            {
                "taskId": "T1",
                "purpose": purpose,
                "context": "Foundation task.",
                "contracts": ["Creates shared module"],
                "filesToRead": ["README.md"],
                "filesToWrite": ["src/shared.py"],
                "skills": ["generic-executor"] if skills is None else skills,
                "executionInstructions": [
                    {
                        "step": 1,
                        "action": "Create shared module",
                        "verification": "Module imports cleanly",
                    }
                ],
                "verification": ["pytest -m unit"],
                "expectedOutput": "Created src/shared.py.",
                "dependencies": [],
            },
            {
                "taskId": "T2",
                "purpose": "Wire adapter",
                "context": "Intermediate task.",
                "contracts": ["Delegates to T1"],
                "filesToRead": ["src/shared.py"],
                "filesToWrite": ["src/adapter.py"],
                "skills": ["generic-executor"],
                "executionInstructions": [
                    {"step": 1, "action": "Add adapter"},
                ],
                "verification": ["pytest -m unit"],
                "expectedOutput": "Created src/adapter.py.",
                "dependencies": [{"taskId": "T1", "handoff": "src/shared.py"}],
            },
            {
                "taskId": "T3",
                "purpose": "Update shared module after T2",
                "context": "Transitively serialized after T1 via T2.",
                "contracts": ["Extends shared module"],
                "filesToRead": ["src/adapter.py"],
                "filesToWrite": ["src/shared.py"],
                "skills": ["generic-executor"],
                "executionInstructions": [
                    {"step": 1, "action": "Finalize shared module"},
                ],
                "verification": ["pytest -m integration"],
                "expectedOutput": "Finalized src/shared.py.",
                "dependencies": [{"taskId": "T2", "handoff": "src/adapter.py"}],
            },
        ],
    }


def test_full_pipeline_init_validate_render_and_overwrite(
    runner: CliRunner,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    monkeypatch.chdir(workspace)

    # Step 1: init-task-packet publishes atomically from stdin.
    init_res = runner.invoke(
        init_task_packet.main,
        ["--output-dir", str(workspace / ".tasks")],
        input=json.dumps(_workflow_packet()),
    )
    assert init_res.exit_code == ExitCode.SUCCESS, init_res.stderr
    packet_file = Path(init_res.stdout.strip())
    assert packet_file.is_file()
    assert packet_file.name.endswith("-end-to-end-plan.json")

    # Step 2: validate-task-structure passes transitive write serialization (BUG-3).
    val_res = runner.invoke(
        validate_task_structure.main,
        ["--state-file", str(packet_file), "--schema", str(_schema_path())],
    )
    assert val_res.exit_code == ExitCode.SUCCESS, val_res.stderr
    assert json.loads(val_res.stdout) == {"valid": True}

    # Step 3: render-task-markdown renders flattened purpose (BUG-2).
    render_res = runner.invoke(
        render_task_markdown.main,
        ["--input", str(packet_file), "--output", ".plans/tasks.md"],
    )
    assert render_res.exit_code == ExitCode.SUCCESS, render_res.stderr
    assert render_res.stdout.strip() == ".plans/tasks.md"
    rendered = (workspace / ".plans" / "tasks.md").read_text(encoding="utf-8")
    assert "Purpose: Deliver slice\\\\1 with multiline purpose\n" in rendered

    # Step 4: bounded edit + --overwrite replaces existing Markdown atomically.
    edited = cast(
        "dict[str, object]",
        json.loads(packet_file.read_text(encoding="utf-8")),
    )
    edited["summary"] = "Revised summary after bounded edit."
    packet_file.write_text(json.dumps(edited, indent=2) + "\n", encoding="utf-8")

    overwrite_res = runner.invoke(
        render_task_markdown.main,
        [
            "--input",
            str(packet_file),
            "--output",
            ".plans/tasks.md",
            "--overwrite",
        ],
    )
    assert overwrite_res.exit_code == ExitCode.SUCCESS, overwrite_res.stderr
    assert "Revised summary after bounded edit." in (
        workspace / ".plans" / "tasks.md"
    ).read_text(encoding="utf-8")


def test_auto_fix_repairs_skills_before_rendering(
    runner: CliRunner,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace = tmp_path / "autofix_ws"
    workspace.mkdir()
    monkeypatch.chdir(workspace)

    state_file = workspace / "state.json"
    broken = _workflow_packet(
        skills=[
            "generic-executor",
            "",
            "generic-executor",
            "doc-a",
            "doc-b",
            "doc-c",
            "doc-d",
        ]
    )
    state_file.write_text(json.dumps(broken, indent=2) + "\n", encoding="utf-8")

    # Initial validation fails (exit 1).
    pre_val = runner.invoke(
        validate_task_structure.main,
        [str(state_file), "--schema", str(_schema_path())],
    )
    assert pre_val.exit_code == ExitCode.FAILURE
    assert json.loads(pre_val.stdout)["valid"] is False

    # --auto-fix repairs skills in place (exit 0, fixed=True).
    fix_res = runner.invoke(
        validate_task_structure.main,
        [
            "--auto-fix",
            "--state-file",
            str(state_file),
            "--schema",
            str(_schema_path()),
        ],
    )
    assert fix_res.exit_code == ExitCode.SUCCESS
    assert json.loads(fix_res.stdout) == {"valid": True, "fixed": True}

    # Repaired packet now renders cleanly.
    render_res = runner.invoke(
        render_task_markdown.main,
        ["--input", str(state_file), "--output", "tasks.md"],
    )
    assert render_res.exit_code == ExitCode.SUCCESS
    assert (workspace / "tasks.md").is_file()


def test_bug7_render_inside_symlinked_cwd_and_exit_codes(
    runner: CliRunner,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_dir = tmp_path / "real"
    real_dir.mkdir()
    symlink_dir = tmp_path / "symlink_cwd"
    symlink_dir.symlink_to(real_dir, target_is_directory=True)

    packet_file = real_dir / "packet.json"
    packet_file.write_text(json.dumps(_workflow_packet()), encoding="utf-8")

    monkeypatch.chdir(symlink_dir)

    # Exit 0 inside symlinked CWD.
    ok_res = runner.invoke(
        render_task_markdown.main,
        ["--input", str(packet_file), "--output", "docs/tasks.md"],
    )
    assert ok_res.exit_code == ExitCode.SUCCESS, ok_res.stderr
    assert ok_res.stdout.strip() == "docs/tasks.md"
    assert (real_dir / "docs" / "tasks.md").is_file()

    # Exit 2 when output escapes CWD.
    esc_res = runner.invoke(
        render_task_markdown.main,
        ["--input", str(packet_file), "--output", str(tmp_path / "outside.md")],
    )
    assert esc_res.exit_code == ExitCode.USAGE

    # Exit 3 when destination already exists without --overwrite.
    dup_res = runner.invoke(
        render_task_markdown.main,
        ["--input", str(packet_file), "--output", "docs/tasks.md"],
    )
    assert dup_res.exit_code == ExitCode.ENVIRONMENT
