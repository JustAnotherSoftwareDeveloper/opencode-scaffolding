"""CLI entry point for validate-skill-meta."""

from __future__ import annotations

import json
from pathlib import Path

import click

from lib.skill_metadata import validate_skill_file


@click.command(name="validate-skill-meta")
@click.argument(
    "skill_paths",
    type=click.Path(exists=True, dir_okay=False, readable=True),
    nargs=-1,
    required=True,
)
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["json", "text"]),
    default="json",
    show_default=True,
    help="Output format.",
)
@click.option(
    "--verbose",
    is_flag=True,
    default=False,
    help="Print diagnostic information to stderr.",
)
def main(
    skill_paths: tuple[str, ...], output_format: str, verbose: bool
) -> None:
    """Validate SKILL_PATHS frontmatter against the skill metadata contract."""
    results = []
    for raw_path in skill_paths:
        path = Path(raw_path)
        if verbose:
            click.echo(f"Validating: {path.resolve()}", err=True)
        result = validate_skill_file(path)
        results.append(result)
        if output_format == "text":
            status = "VALID" if result["valid"] else "INVALID"
            click.echo(f"{status} {path}")
            for err in result["errors"]:
                click.echo(f"  - {err}")

    if output_format == "json":
        payload = results[0] if len(results) == 1 else results
        click.echo(json.dumps(payload, default=str))

    if any(not result["valid"] for result in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
