"""CLI adapter for check-skill workspace validation and selected-path emission."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import click

from cli.runtime import (
    CONTEXT_SETTINGS,
    ExitCode,
    NonEmptyPath,
    emit_error_and_exit,
    interrupt_boundary,
)
from lib.skill_validator import (
    InvalidInputError,
    SkillValidatorError,
    ValidationFailureError,
    run_adapter,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from lib.skill_validator import AdapterResult, Diagnostic

_EPILOG = (
    "\b\nExamples:\n"
    "  check-skill --root . --skill skills/my-skill --selected-paths paths.nul\n"
    "  check-skill --root . --skill skills/my-skill "
    "--require-list reference/a.md --selected-paths paths.nul"
)


def format_diagnostic(value: Diagnostic) -> str:
    """Format one diagnostic as a single human-readable stderr line.

    Returns:
        Formatted diagnostic string (`path[:line]: RULE severity: message`).
    """
    location = f"{value.path}:{value.line}" if value.line is not None else value.path
    return f"{location}: {value.rule} {value.severity}: {value.message}"


def run_check_skill(
    root: Path,
    skill: Path,
    require_list: str | None,
    selected_paths: Path,
    *,
    adapter: Callable[..., AdapterResult] = run_adapter,
) -> None:
    """Execute check-skill validation with shared error and interrupt mapping.

    Raises:
        SystemExit: On validation failure, invalid input, OS error, or interrupt.
    """
    with interrupt_boundary():
        try:
            result = adapter(root, skill, require_list, selected_paths)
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


@click.command(name="check-skill", context_settings=CONTEXT_SETTINGS, epilog=_EPILOG)
@click.option(
    "--root",
    type=NonEmptyPath(
        file_okay=False,
        path_type=Path,
        empty_message="effective root must not be empty",
    ),
    required=True,
    help="Effective repository root used as the containment boundary.",
)
@click.option(
    "--skill",
    type=NonEmptyPath(path_type=Path, empty_message="skill path must not be empty"),
    required=True,
    help="Repo-relative or absolute skill workspace or file inside one.",
)
@click.option("--require-list", help="Colon-separated required disclosure details.")
@click.option(
    "--selected-paths",
    type=NonEmptyPath(
        dir_okay=False,
        path_type=Path,
        empty_message="selected-paths must not be empty",
    ),
    required=True,
    help="Output file for the complete NUL-separated selected paths.",
)
def main(
    root: Path, skill: Path, require_list: str | None, selected_paths: Path
) -> None:
    """Validate one skill workspace and write its selected document path stream."""
    run_check_skill(root, skill, require_list, selected_paths)


if __name__ == "__main__":
    main()
