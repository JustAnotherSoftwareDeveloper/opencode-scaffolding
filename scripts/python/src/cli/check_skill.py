"""CLI adapter for check-skill workspace validation and selected-path emission."""

from __future__ import annotations

from typing import TYPE_CHECKING

import click

from cli.runtime import CONTEXT_SETTINGS, ExitCode, emit_error_and_exit
from lib.skill_validator import (
    InvalidInputError,
    SkillValidatorError,
    ValidationFailureError,
    run_adapter,
)

if TYPE_CHECKING:
    from lib.skill_validator import Diagnostic


def format_diagnostic(value: Diagnostic) -> str:
    """Format one diagnostic as a single human-readable stderr line.

    Args:
        value: Rule diagnostic emitted by the skill validator.

    Returns:
        Formatted diagnostic string (`path[:line]: RULE severity: message`).
    """
    location = value.path
    if value.line is not None:
        location = f"{location}:{value.line}"
    return f"{location}: {value.rule} {value.severity}: {value.message}"


@click.command(name="check-skill", context_settings=CONTEXT_SETTINGS)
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
    """Validate one skill workspace and write its selected document path stream."""
    try:
        result = run_adapter(root, skill, require_list, selected_paths)
    except InvalidInputError as exc:
        emit_error_and_exit(exc, ExitCode.USAGE, cause=exc)
    except ValidationFailureError as exc:
        for diagnostic in exc.diagnostics:
            click.echo(format_diagnostic(diagnostic), err=True)
        raise SystemExit(int(ExitCode.FAILURE)) from exc
    except SkillValidatorError as exc:
        emit_error_and_exit(exc, ExitCode.FAILURE, cause=exc)
    except OSError as exc:
        emit_error_and_exit(
            f"filesystem error during skill validation: {exc}",
            ExitCode.FAILURE,
            cause=exc,
        )

    for diagnostic in result.warnings:
        click.echo(format_diagnostic(diagnostic), err=True)


if __name__ == "__main__":
    main()
