"""Thin Click CLI adapter for deterministic plan-audit verification."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import click

from cli.runtime import (
    CONTEXT_SETTINGS,
    ExitCode,
    emit_error_and_exit,
    format_json,
    interrupt_boundary,
)
from lib.plan_audit import AuditInputError, AuditStatus, PlanAuditError, audit_plan

if TYPE_CHECKING:
    from collections.abc import Callable

    from lib.plan_audit import AuditResult

_EPILOG = (
    "\b\nExamples:\n"
    "  plan-audit --plan-dir .plans/<id> --proposal-dir .proposals/<id> --json\n"
    "  plan-audit --plan-dir .plans/<id> --proposal-dir .proposals/<id>"
)


def run_plan_audit(
    *,
    plan_dir: Path,
    proposal_dir: Path,
    output_path: Path | None = None,
    workspace_root: Path | None = None,
    json_output: bool = False,
    auditor: Callable[..., AuditResult] = audit_plan,
) -> None:
    """Run plan-audit verification with shared error, exit, and interrupt handling.

    Raises:
        SystemExit: On BLOCKED/USAGE (2), FAIL (1), ENVIRONMENT (3), or interrupt.
    """
    with interrupt_boundary():
        try:
            result = auditor(
                plan_dir=plan_dir,
                proposal_dir=proposal_dir,
                output_path=output_path,
                workspace_root=workspace_root,
                write_report=not json_output,
            )
        except AuditInputError as exc:
            emit_error_and_exit(exc, ExitCode.USAGE, cause=exc)
        except PlanAuditError as exc:
            emit_error_and_exit(exc, ExitCode.ENVIRONMENT, cause=exc)

    if json_output:
        click.echo(format_json(result.to_dict(), indent=2))
    else:
        click.echo(result.output_path or str(result.overall))

    if result.overall is AuditStatus.BLOCKED:
        raise SystemExit(int(ExitCode.USAGE))
    if result.overall is AuditStatus.FAIL:
        raise SystemExit(int(ExitCode.FAILURE))


@click.command(name="plan-audit", context_settings=CONTEXT_SETTINGS, epilog=_EPILOG)
@click.option(
    "--plan-dir",
    type=click.Path(file_okay=False, path_type=Path),
    required=True,
    help="Plan snapshot directory (.plans/<epoch-ms>-<slug>/).",
)
@click.option(
    "--proposal-dir",
    type=click.Path(file_okay=False, path_type=Path),
    required=True,
    help="Authoritative proposal baseline (.proposals/<epoch-ms>-<slug>/).",
)
@click.option(
    "--output",
    "output_path",
    type=click.Path(dir_okay=False, path_type=Path),
    default=None,
    help="Optional new report destination under repository-root .audit/.",
)
@click.option(
    "--workspace-root",
    type=click.Path(file_okay=False, path_type=Path),
    default=None,
    help="Repository root directory (defaults to current working directory).",
)
@click.option(
    "--json",
    "json_output",
    is_flag=True,
    help="Print structured JSON result to stdout without writing a report.",
)
def main(
    plan_dir: Path,
    proposal_dir: Path,
    output_path: Path | None,
    workspace_root: Path | None,
    json_output: bool,
) -> None:
    """Run deterministic read-only checks on a proposal-linked plan snapshot."""
    run_plan_audit(
        plan_dir=plan_dir,
        proposal_dir=proposal_dir,
        output_path=output_path,
        workspace_root=workspace_root,
        json_output=json_output,
    )


if __name__ == "__main__":
    main()
