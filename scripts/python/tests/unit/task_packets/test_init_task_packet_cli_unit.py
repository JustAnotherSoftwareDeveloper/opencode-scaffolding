"""Unit tests for cli.init_task_packet adapter and stream seam."""

from __future__ import annotations

import io
import json
from typing import TYPE_CHECKING, override

import pytest

from cli import init_task_packet
from cli.runtime import ExitCode

if TYPE_CHECKING:
    from pathlib import Path

    from click.testing import CliRunner

pytestmark = pytest.mark.unit


def _sample_packet(*, slug: str = "cli-packet") -> dict[str, object]:
    return {
        "summary": "Verify init-task-packet CLI.",
        "slug": slug,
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


class _BrokenStream(io.StringIO):
    @override
    def read(self, size: int | None = -1) -> str:
        raise OSError("broken stdin")


class _InterruptStream(io.StringIO):
    @override
    def read(self, size: int | None = -1) -> str:
        raise KeyboardInterrupt


class TestInitTaskPacketCliUnit:
    def test_mutually_exclusive_flags(
        self,
        runner: CliRunner,
        tmp_path: Path,
    ) -> None:
        result = runner.invoke(
            init_task_packet.main,
            [
                "--output-dir",
                str(tmp_path / "dir"),
                "--output-file",
                str(tmp_path / "out.json"),
            ],
            input="{}",
        )
        assert result.exit_code == ExitCode.USAGE
        assert "mutually exclusive" in result.stderr

    def test_stdin_os_error_and_interrupt(
        self,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        with pytest.raises(SystemExit) as os_exc:
            init_task_packet.run_init_task_packet(
                None,
                None,
                stdin_stream=_BrokenStream(),
            )
        assert os_exc.value.code == int(ExitCode.ENVIRONMENT)
        assert "reading stdin: broken stdin" in capsys.readouterr().err

        with pytest.raises(SystemExit) as int_exc:
            init_task_packet.run_init_task_packet(
                None,
                None,
                stdin_stream=_InterruptStream(),
            )
        assert int_exc.value.code == int(ExitCode.INTERRUPTED)
        assert "Error: interrupted" in capsys.readouterr().err

    def test_invalid_json_and_non_object_json(self, runner: CliRunner) -> None:
        bad_json = runner.invoke(init_task_packet.main, [], input="{not-json")
        assert bad_json.exit_code == ExitCode.USAGE
        assert "stdin is not valid JSON" in bad_json.stderr

        non_obj = runner.invoke(init_task_packet.main, [], input="[1, 2]")
        assert non_obj.exit_code == ExitCode.USAGE
        assert "stdin JSON must be an object" in non_obj.stderr

    def test_invalid_packet_and_environment_errors(
        self,
        runner: CliRunner,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        res_invalid = runner.invoke(
            init_task_packet.main,
            ["--output-dir", str(tmp_path)],
            input=json.dumps(_sample_packet(slug="INVALID SLUG")),
        )
        assert res_invalid.exit_code == ExitCode.USAGE

        existing = tmp_path / "existing.json"
        existing.write_text("{}\n", encoding="utf-8")
        res_exists = runner.invoke(
            init_task_packet.main,
            ["--output-file", str(existing)],
            input=json.dumps(_sample_packet()),
        )
        assert res_exists.exit_code == ExitCode.ENVIRONMENT
        assert "destination already exists" in res_exists.stderr

        monkeypatch.setenv("OPENCODE_REPO_ROOT", str(tmp_path))
        res_schema = runner.invoke(
            init_task_packet.main,
            ["--output-dir", str(tmp_path / "tasks")],
            input=json.dumps(_sample_packet()),
        )
        assert res_schema.exit_code == ExitCode.ENVIRONMENT

    def test_success_output_file_output_dir_and_default_dir(
        self,
        runner: CliRunner,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        payload = json.dumps(_sample_packet(slug="ok-slug"))
        exact = tmp_path / "exact.json"
        r1 = runner.invoke(
            init_task_packet.main,
            ["--output-file", str(exact)],
            input=payload,
        )
        assert r1.exit_code == ExitCode.SUCCESS
        assert r1.stdout.strip() == str(exact)
        assert exact.is_file()

        out_dir = tmp_path / "out"
        r2 = runner.invoke(
            init_task_packet.main,
            ["--output-dir", str(out_dir)],
            input=payload,
        )
        assert r2.exit_code == ExitCode.SUCCESS
        assert r2.stdout.strip().endswith("-ok-slug.json")

        monkeypatch.chdir(tmp_path)
        r3 = runner.invoke(init_task_packet.main, [], input=payload)
        assert r3.exit_code == ExitCode.SUCCESS
        assert (tmp_path / r3.stdout.strip()).is_file()
