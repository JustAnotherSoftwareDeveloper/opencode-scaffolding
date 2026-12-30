"""Unit tests for cli.check_skill adapter transport and error mapping."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
import yaml

from cli import check_skill
from cli.runtime import ExitCode
from lib.skill_validator import Diagnostic, RuleId, Severity

if TYPE_CHECKING:
    from pathlib import Path

    from click.testing import CliRunner

    from lib.skill_validator import AdapterResult

pytestmark = pytest.mark.unit


def _write_valid_skill(
    root: Path,
    *,
    body: str = "\n1. Execute verified check.\n",
    files: dict[str, str] | None = None,
) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    meta: dict[str, object] = {
        "name": root.name,
        "description": "Use when testing check_skill CLI adapter.",
        "class": "operation",
        "selection": {"role": "owner", "tags": {"actions": ["validate"]}},
    }
    (root / "SKILL.md").write_text(
        "---\n" + yaml.safe_dump(meta, sort_keys=False) + "---\n" + body,
        encoding="utf-8",
    )
    for rel, content in (files or {}).items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return root


class TestCheckSkillCliUnit:
    def test_format_diagnostic_with_and_without_line(self) -> None:
        no_line = Diagnostic(
            rule=RuleId.FM_001,
            severity=Severity.ERROR,
            message="bad header",
            path="SKILL.md",
        )
        with_line = Diagnostic(
            rule=RuleId.LINK_001,
            severity=Severity.ERROR,
            message="missing file",
            path="SKILL.md",
            line=7,
        )
        assert (
            check_skill.format_diagnostic(no_line)
            == "SKILL.md: FM-001 error: bad header"
        )
        assert (
            check_skill.format_diagnostic(with_line)
            == "SKILL.md:7: LINK-001 error: missing file"
        )

    def test_cli_exit_codes_and_error_handlers(
        self,
        runner: CliRunner,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        repo = tmp_path / "repo"
        _write_valid_skill(
            repo / "skills" / "clean",
            body="\n1. Follow [guide](reference/guide.md).\n",
            files={"reference/guide.md": "# Guide\n"},
        )
        _write_valid_skill(
            repo / "skills" / "warn",
            files={"reference/candidate.md": "# Advisory\n"},
        )

        clean_out = tmp_path / "clean.nul"
        r_clean = runner.invoke(
            check_skill.main,
            [
                "--root",
                str(repo),
                "--skill",
                "skills/clean",
                "--selected-paths",
                str(clean_out),
            ],
        )
        assert r_clean.exit_code == ExitCode.SUCCESS
        assert r_clean.stderr == ""
        assert clean_out.is_file()

        warn_out = tmp_path / "warn.nul"
        r_warn = runner.invoke(
            check_skill.main,
            [
                "--root",
                str(repo),
                "--skill",
                "skills/warn",
                "--selected-paths",
                str(warn_out),
            ],
        )
        assert r_warn.exit_code == ExitCode.SUCCESS
        assert "ROUTE-001 warning" in r_warn.stderr
        assert warn_out.is_file()

        fail_out = tmp_path / "fail.nul"
        r_fail = runner.invoke(
            check_skill.main,
            [
                "--root",
                str(repo),
                "--skill",
                "skills/warn",
                "--require-list",
                "reference/candidate.md",
                "--selected-paths",
                str(fail_out),
            ],
        )
        assert r_fail.exit_code == ExitCode.FAILURE
        assert "ROUTE-001 error" in r_fail.stderr
        assert not fail_out.exists()

        r_usage = runner.invoke(
            check_skill.main,
            [
                "--root",
                str(repo),
                "--skill",
                "../escape",
                "--selected-paths",
                str(tmp_path / "unused.nul"),
            ],
        )
        assert r_usage.exit_code == ExitCode.USAGE
        assert "escapes the effective root" in r_usage.stderr

        r_prod = runner.invoke(
            check_skill.main,
            [
                "--root",
                str(repo),
                "--skill",
                "skills/clean",
                "--selected-paths",
                str(tmp_path / "no-such-dir" / "out.nul"),
            ],
        )
        assert r_prod.exit_code == ExitCode.FAILURE
        assert "cannot write" in r_prod.stderr

        def _raise_os_error(
            _root: str | Path,
            _skill: str | Path,
            _req: str | None,
            _out: str | Path,
        ) -> AdapterResult:
            raise OSError("disk full")

        with pytest.raises(SystemExit) as os_exc:
            check_skill.run_check_skill(
                repo,
                repo / "skills" / "clean",
                None,
                clean_out,
                adapter=_raise_os_error,
            )
        assert os_exc.value.code == int(ExitCode.FAILURE)
        assert (
            "filesystem error during skill validation: disk full"
            in capsys.readouterr().err
        )

        def _raise_interrupt(
            _root: str | Path,
            _skill: str | Path,
            _req: str | None,
            _out: str | Path,
        ) -> AdapterResult:
            raise KeyboardInterrupt

        with pytest.raises(SystemExit) as int_exc:
            check_skill.run_check_skill(
                repo,
                repo / "skills" / "clean",
                None,
                clean_out,
                adapter=_raise_interrupt,
            )
        assert int_exc.value.code == int(ExitCode.INTERRUPTED)
        assert "Error: interrupted" in capsys.readouterr().err

    def test_empty_path_options_rejected_before_path_normalization(
        self,
        runner: CliRunner,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        repo = tmp_path / "repo"
        _write_valid_skill(repo / "skills" / "clean")
        monkeypatch.chdir(repo)

        cases = [
            (
                "",
                "skills/clean",
                "out-empty-root.nul",
                "effective root must not be empty",
            ),
            (
                "   ",
                "skills/clean",
                "out-ws-root.nul",
                "effective root must not be empty",
            ),
            (str(repo), "", "out-empty-skill.nul", "skill path must not be empty"),
            (str(repo), "skills/clean", "", "selected-paths must not be empty"),
        ]
        for root_arg, skill_arg, out_arg, expected_msg in cases:
            out_path = tmp_path / out_arg if out_arg else None
            res = runner.invoke(
                check_skill.main,
                [
                    "--root",
                    root_arg,
                    "--skill",
                    skill_arg,
                    "--selected-paths",
                    str(out_path) if out_path is not None else "",
                ],
            )
            assert res.exit_code == ExitCode.USAGE
            assert res.stdout == ""
            assert res.stderr == f"Error: {expected_msg}\n"
            if out_path is not None:
                assert not out_path.exists()
