"""Unit tests for Click CLI callbacks of task-packet entry points."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from cli import init_task_packet, render_task_markdown, validate_task_structure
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
        "summary": "Verify CLI callbacks.",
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


class TestInitTaskPacketCliCallbacks:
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

    def test_stdin_os_error_exits_environment(
        self,
        runner: CliRunner,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        class _BrokenStream:
            def read(self) -> str:
                raise OSError("broken stdin")

        def _broken_stream(_name: str) -> _BrokenStream:
            return _BrokenStream()

        monkeypatch.setattr(init_task_packet.click, "get_text_stream", _broken_stream)
        result = runner.invoke(init_task_packet.main, [])
        assert result.exit_code == ExitCode.ENVIRONMENT
        assert "reading stdin: broken stdin" in result.stderr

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
        invalid_pkt = _sample_packet(slug="INVALID SLUG")
        res_invalid = runner.invoke(
            init_task_packet.main,
            ["--output-dir", str(tmp_path)],
            input=json.dumps(invalid_pkt),
        )
        assert res_invalid.exit_code == ExitCode.USAGE

        # Existing output file triggers FileExistsError -> ExitCode.ENVIRONMENT.
        existing = tmp_path / "existing.json"
        existing.write_text("{}\n", encoding="utf-8")
        res_exists = runner.invoke(
            init_task_packet.main,
            ["--output-file", str(existing)],
            input=json.dumps(_sample_packet()),
        )
        assert res_exists.exit_code == ExitCode.ENVIRONMENT
        assert "destination already exists" in res_exists.stderr

        # Missing schema triggers TaskPacketSchemaError -> ExitCode.ENVIRONMENT.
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


class TestRenderTaskMarkdownCliCallbacks:
    def test_bug7_symlinked_cwd_renders_and_overwrites_cleanly(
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

        # Without --overwrite, existing destination exits ENVIRONMENT (3).
        res_dup = runner.invoke(
            render_task_markdown.main,
            ["--input", str(input_file), "--output", "plan/tasks.md"],
        )
        assert res_dup.exit_code == ExitCode.ENVIRONMENT

        # With --overwrite, succeeds.
        res_overwrite = runner.invoke(
            render_task_markdown.main,
            ["--input", str(input_file), "--output", "plan/tasks.md", "--overwrite"],
        )
        assert res_overwrite.exit_code == ExitCode.SUCCESS
        assert res_overwrite.stdout.strip() == "plan/tasks.md"

    def test_usage_and_environment_error_paths(
        self,
        runner: CliRunner,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        workdir = tmp_path / "work"
        workdir.mkdir()
        monkeypatch.chdir(workdir)

        valid_input = workdir / "valid.json"
        valid_input.write_text(json.dumps(_sample_packet()), encoding="utf-8")

        # Output outside CWD -> USAGE (2).
        outside = tmp_path / "outside.md"
        r_out = runner.invoke(
            render_task_markdown.main,
            ["--input", str(valid_input), "--output", str(outside)],
        )
        assert r_out.exit_code == ExitCode.USAGE
        assert "within the current working directory" in r_out.stderr

        # Non-object JSON -> USAGE (2).
        list_input = workdir / "list.json"
        list_input.write_text("[1, 2]", encoding="utf-8")
        r_list = runner.invoke(
            render_task_markdown.main,
            ["--input", str(list_input), "--output", "list.md"],
        )
        assert r_list.exit_code == ExitCode.USAGE
        assert "input JSON must be an object" in r_list.stderr

        # Malformed JSON -> USAGE (2).
        bad_json = workdir / "bad.json"
        bad_json.write_text("{bad", encoding="utf-8")
        r_bad = runner.invoke(
            render_task_markdown.main,
            ["--input", str(bad_json), "--output", "bad.md"],
        )
        assert r_bad.exit_code == ExitCode.USAGE

        # Non-UTF-8 input -> FileReadError -> ENVIRONMENT (3).
        bad_utf8 = workdir / "bytes.json"
        bad_utf8.write_bytes(b"\xff\xfe\x00")
        r_utf8 = runner.invoke(
            render_task_markdown.main,
            ["--input", str(bad_utf8), "--output", "utf8.md"],
        )
        assert r_utf8.exit_code == ExitCode.ENVIRONMENT

        # Missing schema -> TaskPacketSchemaError -> ENVIRONMENT (3).
        monkeypatch.setenv("OPENCODE_REPO_ROOT", str(tmp_path))
        r_schema = runner.invoke(
            render_task_markdown.main,
            ["--input", str(valid_input), "--output", "missing_schema.md"],
        )
        assert r_schema.exit_code == ExitCode.ENVIRONMENT


class TestValidateTaskStructureCliCallbacks:
    def test_usage_guard_combinations(
        self,
        runner: CliRunner,
        tmp_path: Path,
    ) -> None:
        schema = str(_canonical_schema_path())
        pkt = tmp_path / "pkt.json"
        pkt.write_text(json.dumps(_sample_packet()), encoding="utf-8")

        r1 = runner.invoke(
            validate_task_structure.main,
            [str(pkt), "--state-file", str(pkt), "--schema", schema],
        )
        assert r1.exit_code == ExitCode.USAGE

        r2 = runner.invoke(
            validate_task_structure.main,
            ["--stdin", "--state-file", str(pkt), "--schema", schema],
        )
        assert r2.exit_code == ExitCode.USAGE

        r3 = runner.invoke(
            validate_task_structure.main,
            [str(pkt), "--stdin", "--schema", schema],
        )
        assert r3.exit_code == ExitCode.USAGE

        r4 = runner.invoke(
            validate_task_structure.main,
            ["--schema", schema],
        )
        assert r4.exit_code == ExitCode.USAGE

        r5 = runner.invoke(
            validate_task_structure.main,
            [str(pkt), "--auto-fix", "--schema", schema],
        )
        assert r5.exit_code == ExitCode.USAGE

    def test_schema_loading_and_compilation_errors(
        self,
        runner: CliRunner,
        tmp_path: Path,
    ) -> None:
        pkt = tmp_path / "pkt.json"
        pkt.write_text(json.dumps(_sample_packet()), encoding="utf-8")

        # Invalid JSON schema fails load_schema -> ENVIRONMENT (3).
        bad_json_schema = tmp_path / "bad_schema.json"
        bad_json_schema.write_text("{broken", encoding="utf-8")
        r_load = runner.invoke(
            validate_task_structure.main,
            [str(pkt), "--schema", str(bad_json_schema)],
        )
        assert r_load.exit_code == ExitCode.ENVIRONMENT
        assert "failed to load schema" in r_load.stderr

        # Invalid Draft-07 spec passes load_schema but fails validate() -> ENVIRONMENT.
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

        # Non-repairable failure exits FAILURE (1).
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

        # Malformed JSON exits USAGE (2).
        bad_json = tmp_path / "bad.json"
        bad_json.write_text("{not-json", encoding="utf-8")
        r_json = runner.invoke(
            validate_task_structure.main,
            ["--auto-fix", "--state-file", str(bad_json), "--schema", schema],
        )
        assert r_json.exit_code == ExitCode.USAGE
        assert "auto-fix failed" in r_json.stderr

        # Non-UTF-8 bytes exits ENVIRONMENT (3).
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
    ) -> None:
        schema = str(_canonical_schema_path())
        pkt_path = tmp_path / "valid.json"
        pkt_text = json.dumps(_sample_packet())
        pkt_path.write_text(pkt_text, encoding="utf-8")

        # --state-file without --auto-fix.
        r_state = runner.invoke(
            validate_task_structure.main,
            ["--state-file", str(pkt_path), "--schema", schema],
        )
        assert r_state.exit_code == ExitCode.SUCCESS
        assert json.loads(r_state.stdout) == {"valid": True}

        # Positional file_path.
        r_file = runner.invoke(
            validate_task_structure.main,
            [str(pkt_path), "--schema", schema],
        )
        assert r_file.exit_code == ExitCode.SUCCESS
        assert json.loads(r_file.stdout) == {"valid": True}

        # --stdin valid and invalid.
        r_stdin = runner.invoke(
            validate_task_structure.main,
            ["--stdin", "--schema", schema],
            input=pkt_text,
        )
        assert r_stdin.exit_code == ExitCode.SUCCESS

        r_stdin_bad_json = runner.invoke(
            validate_task_structure.main,
            ["--stdin", "--schema", schema],
            input="{bad",
        )
        assert r_stdin_bad_json.exit_code == ExitCode.USAGE
        assert "invalid JSON input" in r_stdin_bad_json.stderr

        r_stdin_fail = runner.invoke(
            validate_task_structure.main,
            ["--stdin", "--schema", schema],
            input=json.dumps(_sample_packet(slug="INVALID")),
        )
        assert r_stdin_fail.exit_code == ExitCode.FAILURE
        assert json.loads(r_stdin_fail.stdout)["valid"] is False

        # Non-UTF-8 input file -> ENVIRONMENT (3).
        bad_bytes = tmp_path / "raw.json"
        bad_bytes.write_bytes(b"\xff\xfe")
        r_read = runner.invoke(
            validate_task_structure.main,
            [str(bad_bytes), "--schema", schema],
        )
        assert r_read.exit_code == ExitCode.ENVIRONMENT
        assert "failed to read input" in r_read.stderr
