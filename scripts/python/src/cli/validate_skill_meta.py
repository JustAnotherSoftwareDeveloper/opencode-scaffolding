"""Validate skill SKILL.md YAML frontmatter with validate-skill-meta.

Invoke from the project context with ``uv run --directory
<scripts-python-dir> validate-skill-meta <skill-path> [options]``.

Exit codes:
  0 — Validation passed (valid: true).
  1 — Validation failed (valid: false, errors listed).
  2 — User error (invalid arguments).
"""

from __future__ import annotations

import json
from pathlib import Path

import click

from lib.skill_metadata.projection import validate_skill_file


@click.command(name="validate-skill-meta")
@click.argument(
    "skill_paths",
    type=click.Path(exists=True, dir_okay=False, readable=True),
    nargs=-1,
    required=True,
)
@click.option(
    "--format",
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
def main(skill_paths: tuple[str, ...], format: str, verbose: bool) -> None:
    """Validate SKILL_PATHS frontmatter name, description, and class fields.

    SKILL_PATHS are one or more paths to SKILL.md files.
    """
    paths = [Path(skill_path) for skill_path in skill_paths]
    results = []

    for path in paths:
        if verbose:
            click.echo(f"Validating: {path.resolve()}", err=True)
        result = validate_skill_file(path)
        results.append(result)

        if format == "text":
            if result["valid"]:
                click.echo(f"VALID {path}")
            else:
                click.echo(f"INVALID {path}")
                for err in result["errors"]:
                    click.echo(f"  - {err}")

    if format == "json":
        output = results[0] if len(results) == 1 else results
        click.echo(json.dumps(output, default=str))

    if any(not result["valid"] for result in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()  # pragma: no cover
