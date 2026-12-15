"""CLI entry point for plan-audit."""

from __future__ import annotations

import json
from pathlib import Path

import click

from lib.plan_audit import AuditInputError, audit_plan


@click.command(name="plan-audit")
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
    default=False,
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
    try:
        result = audit_plan(
            plan_dir=plan_dir,
            proposal_dir=proposal_dir,
            output_path=output_path,
            workspace_root=workspace_root,
            write_report=not json_output,
        )
    except AuditInputError as exc:
        click.echo(f"Error: {exc}", err=True)
        raise SystemExit(2) from exc

    if json_output:
        click.echo(json.dumps(result.to_dict(), indent=2))
    else:
        click.echo(result.output_path or result.overall)

    if result.overall == "BLOCKED":
        raise SystemExit(2)
    if result.overall == "FAIL":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
