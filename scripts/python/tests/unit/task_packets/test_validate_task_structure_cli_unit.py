"""Unit tests for cli.validate_task_structure adapter and stream seam."""

from __future__ import annotations

import io
import json
from typing import TYPE_CHECKING, override

import pytest

from cli import validate_task_structure
from cli.runtime import ExitCode
from lib.task_packets import default_repo_root

if TYPE_CHECKING:
    from pathlib import Path

    from click.testing import CliRunner

pytestmark = pytest.mark.unit


def _canonical_schema_path() -> Path:
    return default_repo_root() / "schemas" / "task-packet.schema.json"


def _sample_packet(
    *,
    slug: str = "cli-packet",
    skills: list[str] | None = None,
) -> dict[str, object]:
    return {
        "summary": "Verify validate-task-structure CLI.",
        "slug": slug,
        "planningContext": {
            "planningSkills": ["python-domain-planning"],
            "assumptions": ["Hermetic workspace"],
            "sharedContracts": ["JSON envelope"],
        },
        "tasks": [
            {
                "taskId": "T1",
                "purpose": "Single step",
                "context": "Observed facts.",
                "contracts": ["Exit 0 on success"],
                "filesToRead": ["README.md"],
                "filesToWrite": ["src/out.py"],
                "skills": ["generic-executor"] if skills is None else skills,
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


class TestValidateTaskStructureCliUnit:
    def test_usage_guard_combinations(
        self,
        runner: CliRunner,
        tmp_path: Path,
    ) -> None:
        schema = str(_canonical_schema_path())
        pkt = tmp_path / "pkt.json"
        pkt.write_text(json.dumps(_sample_packet()), encoding="utf-8")

        for args in (
            [str(pkt), "--state-file", str(pkt), "--schema", schema],
            ["--stdin", "--state-file", str(pkt), "--schema", schema],
            [str(pkt), "--stdin", "--schema", schema],
            ["--schema", schema],
            [str(pkt), "--auto-fix", "--schema", schema],
        ):
            res = runner.invoke(validate_task_structure.main, args)
            assert res.exit_code == ExitCode.USAGE

    def test_schema_loading_and_compilation_errors(
        self,
        runner: CliRunner,
        tmp_path: Path,
    ) -> None:
        pkt = tmp_path / "pkt.json"
        pkt.write_text(json.dumps(_sample_packet()), encoding="utf-8")

        bad_json_schema = tmp_path / "bad_schema.json"
        bad_json_schema.write_text("{broken", encoding="utf-8")
        r_load = runner.invoke(
            validate_task_structure.main,
            [str(pkt), "--schema", str(bad_json_schema)],
        )
        assert r_load.exit_code == ExitCode.ENVIRONMENT
        assert "failed to load schema" in r_load.stderr

        bad_draft7 = tmp_path / "bad_draft7.json"
        bad_draft7.write_text('{"type": 123}', encoding="utf-8")
        r_val = runner.invoke(
            validate_task_structure.main,
            [str(pkt), "--schema", str(bad_draft7)],
        )
        assert r_val.exit_code == ExitCode.ENVIRONMENT
        assert "failed to load schema" in r_val.stderr

    def test_auto_fix_modes_and_errors(
        self,
        runner: CliRunner,
        tmp_path: Path,
    ) -> None:
        schema = str(_canonical_schema_path())

        fixable = tmp_path / "fixable.json"
        fixable.write_text(
            json.dumps(_sample_packet(skills=["owner", "", "owner", "doc"])),
            encoding="utf-8",
        )
        r_fix = runner.invoke(
            validate_task_structure.main,
            ["--auto-fix", "--state-file", str(fixable), "--schema", schema],
        )
        assert r_fix.exit_code == ExitCode.SUCCESS
        assert json.loads(r_fix.stdout) == {"valid": True, "fixed": True}

        unfixable = tmp_path / "unfixable.json"
        unfixable.write_text(
            json.dumps(_sample_packet(slug="INVALID")),
            encoding="utf-8",
        )
        r_fail = runner.invoke(
            validate_task_structure.main,
            ["--auto-fix", "--state-file", str(unfixable), "--schema", schema],
        )
        assert r_fail.exit_code == ExitCode.FAILURE
        assert json.loads(r_fail.stdout)["valid"] is False

        bad_json = tmp_path / "bad.json"
        bad_json.write_text("{not-json", encoding="utf-8")
        r_json = runner.invoke(
            validate_task_structure.main,
            ["--auto-fix", "--state-file", str(bad_json), "--schema", schema],
        )
        assert r_json.exit_code == ExitCode.USAGE
        assert "auto-fix failed" in r_json.stderr

        bad_utf8 = tmp_path / "bad_utf8.json"
        bad_utf8.write_bytes(b"\xff\xfe")
        r_utf8 = runner.invoke(
            validate_task_structure.main,
            ["--auto-fix", "--state-file", str(bad_utf8), "--schema", schema],
        )
        assert r_utf8.exit_code == ExitCode.ENVIRONMENT
        assert "auto-fix failed" in r_utf8.stderr

    def test_standard_validation_inputs_and_errors(
        self,
        runner: CliRunner,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        schema_path = _canonical_schema_path()
        schema = str(schema_path)
        pkt_path = tmp_path / "valid.json"
        pkt_text = json.dumps(_sample_packet())
        pkt_path.write_text(pkt_text, encoding="utf-8")

        r_state = runner.invoke(
            validate_task_structure.main,
            ["--state-file", str(pkt_path), "--schema", schema],
        )
        assert r_state.exit_code == ExitCode.SUCCESS
        assert json.loads(r_state.stdout) == {"valid": True}

        r_file = runner.invoke(
            validate_task_structure.main,
            [str(pkt_path), "--schema", schema],
        )
        assert r_file.exit_code == ExitCode.SUCCESS
        assert json.loads(r_file.stdout) == {"valid": True}

        r_stdin = runner.invoke(
            validate_task_structure.main,
            ["--stdin", "--schema", schema],
            input=pkt_text,
        )
        assert r_stdin.exit_code == ExitCode.SUCCESS

        r_stdin_bad = runner.invoke(
            validate_task_structure.main,
            ["--stdin", "--schema", schema],
            input="{bad",
        )
        assert r_stdin_bad.exit_code == ExitCode.USAGE
        assert "invalid JSON input" in r_stdin_bad.stderr

        r_stdin_fail = runner.invoke(
            validate_task_structure.main,
            ["--stdin", "--schema", schema],
            input=json.dumps(_sample_packet(slug="INVALID")),
        )
        assert r_stdin_fail.exit_code == ExitCode.FAILURE
        assert json.loads(r_stdin_fail.stdout)["valid"] is False

        bad_bytes = tmp_path / "raw.json"
        bad_bytes.write_bytes(b"\xff\xfe")
        r_read = runner.invoke(
            validate_task_structure.main,
            [str(bad_bytes), "--schema", schema],
        )
        assert r_read.exit_code == ExitCode.ENVIRONMENT
        assert "failed to read input" in r_read.stderr

        with pytest.raises(SystemExit) as os_exc:
            validate_task_structure.run_validate_task_structure_cmd(
                file_path=None,
                stdin=True,
                state_file=None,
                auto_fix=False,
                schema=schema_path,
                stdin_stream=_BrokenStream(),
            )
        assert os_exc.value.code == int(ExitCode.ENVIRONMENT)
        assert "failed to read input: broken stdin" in capsys.readouterr().err

        with pytest.raises(SystemExit) as int_exc:
            validate_task_structure.run_validate_task_structure_cmd(
                file_path=None,
                stdin=True,
                state_file=None,
                auto_fix=False,
                schema=schema_path,
                stdin_stream=_InterruptStream(),
            )
        assert int_exc.value.code == int(ExitCode.INTERRUPTED)
        assert "Error: interrupted" in capsys.readouterr().err
