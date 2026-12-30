"""CLI adapter for validate-skill-meta canonical `SKILL.md` frontmatter validation."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import click

from cli.runtime import (
    CONTEXT_SETTINGS,
    ExitCode,
    OutputFormat,
    emit_error_and_exit,
    format_json,
    interrupt_boundary,
)
from lib.fs import FileReadError, resolve_path
from lib.skill_metadata import serialize_validation_result, validate_skill_file

if TYPE_CHECKING:
    from collections.abc import Callable

    from lib.skill_metadata import SkillValidationResult

_EPILOG = (
    "\b\nExamples:\n"
    "  validate-skill-meta skills/my-skill/SKILL.md\n"
    "  validate-skill-meta skills/*/SKILL.md --format text"
)


def run_validate_skill_meta(
    skill_paths: tuple[Path, ...],
    output_format: str,
    verbose: bool,
    *,
    validator: Callable[[Path], SkillValidationResult] = validate_skill_file,
) -> None:
    """Validate skill frontmatter files with shared interrupt and exit mapping.

    Args:
        skill_paths: Candidate `SKILL.md` paths to validate.
        output_format: Either `json` or `text`.
        verbose: Print per-file progress lines to stderr.
        validator: Injectable file validator defaulting to `validate_skill_file`.

    Raises:
        SystemExit: With ExitCode.FAILURE when any file fails validation.
    """
    payloads: list[dict[str, object]] = []
    any_invalid = False
    with interrupt_boundary():
        for path in skill_paths:
            if verbose:
                try:
                    resolved_path = resolve_path(path)
                except FileReadError as exc:
                    emit_error_and_exit(exc, ExitCode.ENVIRONMENT, cause=exc)
                click.echo(f"Validating: {resolved_path}", err=True)
            result = validator(path)
            payloads.append(serialize_validation_result(result))
            if not result.valid:
                any_invalid = True
            if output_format == OutputFormat.TEXT:
                status = "VALID" if result.valid else "INVALID"
                click.echo(f"{status} {path}")
                for err in result.errors:
                    click.echo(f"  - {err}")

    if output_format == OutputFormat.JSON:
        output_payload: object = payloads[0] if len(payloads) == 1 else payloads
        click.echo(format_json(output_payload))
    if any_invalid:
        raise SystemExit(int(ExitCode.FAILURE))


@click.command(
    name="validate-skill-meta", context_settings=CONTEXT_SETTINGS, epilog=_EPILOG
)
@click.argument(
    "skill_paths",
    type=click.Path(exists=True, dir_okay=False, readable=True, path_type=Path),
    nargs=-1,
    required=True,
)
@click.option(
    "--format",
    "output_format",
    type=click.Choice([OutputFormat.JSON.value, OutputFormat.TEXT.value]),
    default=OutputFormat.JSON.value,
    show_default=True,
    help="Output format written to stdout.",
)
@click.option(
    "--verbose",
    is_flag=True,
    default=False,
    help="Print per-file diagnostic progress to stderr.",
)
def main(
    skill_paths: tuple[Path, ...],
    output_format: str,
    verbose: bool,
) -> None:
    """Validate SKILL_PATHS frontmatter against the skill metadata contract."""
    run_validate_skill_meta(skill_paths, output_format, verbose)


if __name__ == "__main__":
    main()
