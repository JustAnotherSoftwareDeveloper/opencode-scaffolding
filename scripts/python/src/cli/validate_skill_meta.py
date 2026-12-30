"""CLI adapter for validate-skill-meta canonical `SKILL.md` frontmatter validation."""

from __future__ import annotations

from pathlib import Path

import click

from cli.runtime import CONTEXT_SETTINGS, ExitCode, OutputFormat, format_json
from lib.skill_metadata import serialize_validation_result, validate_skill_file


@click.command(name="validate-skill-meta", context_settings=CONTEXT_SETTINGS)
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
    payloads: list[dict[str, object]] = []
    any_invalid = False
    for path in skill_paths:
        if verbose:
            click.echo(f"Validating: {path.resolve()}", err=True)
        result = validate_skill_file(path)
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


if __name__ == "__main__":
    main()
