r"""Emit the canonical selected-skill path stream for the Bun skill profile.

Invoke from the project context with:

  uv run --project scripts/python python -m cli.check_skill \\
      --root <effective-repo-root> --skill <workspace-or-file> \\
      [--require-list reference/a.md:reference/b.md] \\
      --selected-paths <stream-file>

Exit codes:
  0 -- Clean or advisory canonical result; the selected-path stream was written.
  1 -- Canonical rule error, no selected paths, or a producer failure.
  2 -- Invalid root, skill, require-list, or option input (Click also uses 2).
"""

from __future__ import annotations

import click

from lib.skill_validator.canonical.diagnostics import Diagnostic
from lib.skill_validator.canonical.transport import (
    InvalidInputError,
    ProducerError,
    SelectionError,
    ValidationFailureError,
    run_adapter,
)


def format_diagnostic(value: Diagnostic) -> str:
    """Format one diagnostic for a human-readable stderr line."""
    location = value.path
    if value.line is not None:
        location = f"{location}:{value.line}"
    return f"{location}: {value.rule} {value.severity}: {value.message}"


@click.command(name="check-skill")
@click.option(
    "--root",
    "root",
    required=True,
    help="Effective repository root used as the containment boundary.",
)
@click.option(
    "--skill",
    "skill",
    required=True,
    help="Repo-relative or absolute skill workspace or file inside one.",
)
@click.option(
    "--require-list",
    "require_list",
    default=None,
    help="Optional skill-relative colon-separated disclosure details.",
)
@click.option(
    "--selected-paths",
    "selected_paths",
    required=True,
    help="Output file for the complete NUL-separated selected paths.",
)
def main(
    root: str,
    skill: str,
    require_list: str | None,
    selected_paths: str,
) -> None:
    """Validate one skill and write its selected document path stream."""
    try:
        result = run_adapter(root, skill, require_list, selected_paths)
    except InvalidInputError as exc:
        click.echo(f"Error: {exc}", err=True)
        raise SystemExit(2) from exc
    except ValidationFailureError as exc:
        for diagnostic in exc.diagnostics:
            click.echo(format_diagnostic(diagnostic), err=True)
        raise SystemExit(1) from exc
    except (SelectionError, ProducerError) as exc:
        click.echo(f"Error: {exc}", err=True)
        raise SystemExit(1) from exc
    except Exception as exc:  # noqa: BLE001 - fail closed on producer errors
        click.echo(f"Error: unexpected adapter failure: {exc}", err=True)
        raise SystemExit(1) from exc

    for diagnostic in result.warnings:
        click.echo(format_diagnostic(diagnostic), err=True)


if __name__ == "__main__":  # pragma: no cover
    main()
