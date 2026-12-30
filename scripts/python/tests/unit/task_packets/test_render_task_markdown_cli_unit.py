"""Unit tests for cli.render_task_markdown adapter and interrupt handling."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from cli import render_task_markdown
from cli.runtime import ExitCode

if TYPE_CHECKING:
    from pathlib import Path

    from click.testing import CliRunner

pytestmark = pytest.mark.unit


def _sample_packet() -> dict[str, object]:
    return {
        "summary": "Verify render-task-markdown CLI.",
        "slug": "render-cli",
        "planningContext": {
            "planningSkills": ["python-domain-planning"],
            "assumptions": ["Hermetic workspace"],
            "sharedContracts": ["JSON envelope"],
        },
        "tasks": [
            {
                "taskId": "T1",
                "purpose": "Single step\nwith newline",
                "context": "Observed facts.",
                "contracts": ["Exit 0 on success"],
                "filesToRead": ["README.md"],
                "filesToWrite": ["src/out.py"],
                "skills": ["generic-executor"],
                "executionInstructions": [
                    {"step": 1, "action": "Run check", "verification": "Passes"}
                ],
                "verification": ["pytest -m unit"],
                "expectedOutput": "Summary.",
                "dependencies": [],
            }
        ],
    }


class TestRenderTaskMarkdownCliUnit:
    def test_symlinked_cwd_renders_and_overwrites_cleanly(
        self,
        runner: CliRunner,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        real_dir = tmp_path / "real_workspace"
        real_dir.mkdir()
        link_dir = tmp_path / "symlink_workspace"
        link_dir.symlink_to(real_dir, target_is_directory=True)

        input_file = real_dir / "packet.json"
        input_file.write_text(json.dumps(_sample_packet()), encoding="utf-8")

        monkeypatch.chdir(link_dir)
        res = runner.invoke(
            render_task_markdown.main,
            ["--input", str(input_file), "--output", "plan/tasks.md"],
        )
        assert res.exit_code == ExitCode.SUCCESS
        assert res.stdout.strip() == "plan/tasks.md"
        assert (real_dir / "plan" / "tasks.md").is_file()

        res_dup = runner.invoke(
            render_task_markdown.main,
            ["--input", str(input_file), "--output", "plan/tasks.md"],
        )
        assert res_dup.exit_code == ExitCode.ENVIRONMENT

        res_overwrite = runner.invoke(
            render_task_markdown.main,
            ["--input", str(input_file), "--output", "plan/tasks.md", "--overwrite"],
        )
        assert res_overwrite.exit_code == ExitCode.SUCCESS
        assert res_overwrite.stdout.strip() == "plan/tasks.md"

    def test_usage_environment_and_interrupt_error_paths(
        self,
        runner: CliRunner,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        workdir = tmp_path / "work"
        workdir.mkdir()
        monkeypatch.chdir(workdir)

        valid_input = workdir / "valid.json"
        valid_input.write_text(json.dumps(_sample_packet()), encoding="utf-8")

        outside = tmp_path / "outside.md"
        r_out = runner.invoke(
            render_task_markdown.main,
            ["--input", str(valid_input), "--output", str(outside)],
        )
        assert r_out.exit_code == ExitCode.USAGE
        assert "within the current working directory" in r_out.stderr

        list_input = workdir / "list.json"
        list_input.write_text("[1, 2]", encoding="utf-8")
        r_list = runner.invoke(
            render_task_markdown.main,
            ["--input", str(list_input), "--output", "list.md"],
        )
        assert r_list.exit_code == ExitCode.USAGE
        assert "input JSON must be an object" in r_list.stderr

        bad_json = workdir / "bad.json"
        bad_json.write_text("{bad", encoding="utf-8")
        r_bad = runner.invoke(
            render_task_markdown.main,
            ["--input", str(bad_json), "--output", "bad.md"],
        )
        assert r_bad.exit_code == ExitCode.USAGE

        bad_model = workdir / "bad_model.json"
        bad_model.write_text('{"unexpected": true}', encoding="utf-8")
        r_model = runner.invoke(
            render_task_markdown.main,
            ["--input", str(bad_model), "--output", "bad_model.md"],
        )
        assert r_model.exit_code == ExitCode.USAGE

        bad_utf8 = workdir / "bytes.json"
        bad_utf8.write_bytes(b"\xff\xfe\x00")
        r_utf8 = runner.invoke(
            render_task_markdown.main,
            ["--input", str(bad_utf8), "--output", "utf8.md"],
        )
        assert r_utf8.exit_code == ExitCode.ENVIRONMENT

        monkeypatch.setenv("OPENCODE_REPO_ROOT", str(tmp_path))
        r_schema = runner.invoke(
            render_task_markdown.main,
            ["--input", str(valid_input), "--output", "missing_schema.md"],
        )
        assert r_schema.exit_code == ExitCode.ENVIRONMENT

        def _raise_interrupt(*_args: object, **_kw: object) -> Path:
            raise KeyboardInterrupt

        with pytest.raises(SystemExit) as int_exc:
            render_task_markdown.run_render_task_markdown(
                valid_input,
                workdir / "out.md",
                False,
                renderer=_raise_interrupt,
            )
        assert int_exc.value.code == int(ExitCode.INTERRUPTED)
        assert "Error: interrupted" in capsys.readouterr().err

        loop_a = workdir / "loop_a"
        loop_b = workdir / "loop_b"
        loop_a.symlink_to(loop_b)
        loop_b.symlink_to(loop_a)

        def _return_loop(*_args: object, **_kw: object) -> Path:
            return loop_a

        with pytest.raises(SystemExit) as loop_exc:
            render_task_markdown.run_render_task_markdown(
                valid_input,
                workdir / "out.md",
                False,
                renderer=_return_loop,
            )
        assert loop_exc.value.code == int(ExitCode.ENVIRONMENT)
        assert capsys.readouterr().err.startswith("Error: ")
