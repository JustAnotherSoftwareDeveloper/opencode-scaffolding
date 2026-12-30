"""Unit tests for cli.plan_audit runner exit codes and injectable auditor seam."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from cli import plan_audit as plan_audit_cli
from cli.runtime import ExitCode
from lib.plan_audit import (
    AuditInputError,
    AuditIOError,
    AuditResult,
    AuditStatus,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from click.testing import CliRunner

pytestmark = pytest.mark.unit


def _stub_factory(
    workspace: Path,
    overall: AuditStatus,
    output_path: str | None,
) -> Callable[..., AuditResult]:
    def _run(**_kw: object) -> AuditResult:
        return AuditResult(
            audit_id="audit-1",
            timestamp="2026-12-30T00:00:00Z",
            plan_dir=str(workspace),
            proposal_dir=str(workspace),
            output_path=output_path,
            overall=overall,
        )

    return _run


def test_plan_audit_runner_exit_codes_and_modes(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    plan_audit_cli.run_plan_audit(
        plan_dir=tmp_path,
        proposal_dir=tmp_path,
        workspace_root=tmp_path,
        json_output=True,
        auditor=_stub_factory(tmp_path, AuditStatus.PASS, None),
    )
    assert json.loads(capsys.readouterr().out)["overall"] == "PASS"

    report_str = str(tmp_path / ".audit" / "r.md")
    plan_audit_cli.run_plan_audit(
        plan_dir=tmp_path,
        proposal_dir=tmp_path,
        workspace_root=tmp_path,
        json_output=False,
        auditor=_stub_factory(tmp_path, AuditStatus.CONDITIONAL_PASS, report_str),
    )
    assert capsys.readouterr().out.strip() == report_str

    with pytest.raises(SystemExit) as fail_exc:
        plan_audit_cli.run_plan_audit(
            plan_dir=tmp_path,
            proposal_dir=tmp_path,
            workspace_root=tmp_path,
            auditor=_stub_factory(tmp_path, AuditStatus.FAIL, None),
        )
    assert fail_exc.value.code == int(ExitCode.FAILURE)

    with pytest.raises(SystemExit) as blocked_exc:
        plan_audit_cli.run_plan_audit(
            plan_dir=tmp_path,
            proposal_dir=tmp_path,
            workspace_root=tmp_path,
            json_output=True,
            auditor=_stub_factory(tmp_path, AuditStatus.BLOCKED, None),
        )
    assert blocked_exc.value.code == int(ExitCode.USAGE)


def test_plan_audit_runner_error_and_interrupt_mapping(
    runner: CliRunner,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    cli_res = runner.invoke(
        plan_audit_cli.main,
        [
            "--plan-dir",
            str(tmp_path / "missing-plan"),
            "--proposal-dir",
            str(tmp_path / "missing-proposal"),
        ],
    )
    assert cli_res.exit_code == int(ExitCode.USAGE)
    assert "Error:" in cli_res.stderr

    def _raise_input(**_kw: object) -> AuditResult:
        raise AuditInputError("bad input")

    with pytest.raises(SystemExit) as input_exc:
        plan_audit_cli.run_plan_audit(
            plan_dir=tmp_path,
            proposal_dir=tmp_path,
            workspace_root=tmp_path,
            auditor=_raise_input,
        )
    assert input_exc.value.code == int(ExitCode.USAGE)
    assert "Error: bad input" in capsys.readouterr().err

    def _raise_io(**_kw: object) -> AuditResult:
        raise AuditIOError("disk full")

    with pytest.raises(SystemExit) as io_exc:
        plan_audit_cli.run_plan_audit(
            plan_dir=tmp_path,
            proposal_dir=tmp_path,
            workspace_root=tmp_path,
            auditor=_raise_io,
        )
    assert io_exc.value.code == int(ExitCode.ENVIRONMENT)
    assert "Error: disk full" in capsys.readouterr().err

    def _raise_interrupt(**_kw: object) -> AuditResult:
        raise KeyboardInterrupt

    with pytest.raises(SystemExit) as int_exc:
        plan_audit_cli.run_plan_audit(
            plan_dir=tmp_path,
            proposal_dir=tmp_path,
            workspace_root=tmp_path,
            auditor=_raise_interrupt,
        )
    assert int_exc.value.code == int(ExitCode.INTERRUPTED)
    assert "Error: interrupted" in capsys.readouterr().err
