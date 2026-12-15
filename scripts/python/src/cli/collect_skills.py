"""CLI entry point for collect-skills."""

from __future__ import annotations

from pathlib import Path

import click

from lib.skill_catalog import CatalogDiscoveryError, SkillClass, collect_skills

VALID_CLASS_NAMES = [member.value for member in SkillClass]


@click.command(name="collect-skills")
@click.option(
    "--project-root",
    type=click.Path(file_okay=False, dir_okay=True, readable=True),
    default=str(Path.cwd()),
    show_default=True,
    help="Project root directory.",
)
@click.option(
    "--config-dir",
    type=click.Path(file_okay=False, dir_okay=True, readable=True),
    default=str(Path.home() / ".config" / "opencode"),
    show_default=True,
    help="Global configuration directory.",
)
@click.option(
    "--extra-paths",
    type=click.Path(file_okay=False, dir_okay=True, readable=True),
    multiple=True,
    default=[],
    help="Additional scan directories (repeatable).",
)
@click.option(
    "--include-archive",
    is_flag=True,
    default=False,
    help="Include archive/ directories in skill discovery.",
)
@click.option(
    "--class",
    "class_filters",
    type=click.Choice(VALID_CLASS_NAMES),
    multiple=True,
    default=[],
    help="Filter skills to specific SkillClass values (repeatable).",
)
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    default=False,
    help="Print warnings and diagnostics to stderr.",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(file_okay=True, dir_okay=False, writable=True),
    default=None,
    help="Write JSON output to file instead of stdout.",
)
def main(
    project_root: str,
    config_dir: str,
    extra_paths: tuple[str, ...],
    include_archive: bool,
    class_filters: tuple[str, ...],
    verbose: bool,
    output: str | None,
) -> None:
    """Discover OpenCode skills and emit a deduplicated JSON catalog."""
    try:
        result = collect_skills(
            project_root=Path(project_root),
            config_dir=Path(config_dir),
            extra_paths=[Path(item) for item in extra_paths],
            include_archive=include_archive,
            class_filters=class_filters,
            output_path=Path(output) if output else None,
        )
    except (CatalogDiscoveryError, OSError) as exc:
        click.echo(f"Error: {exc}", err=True)
        raise SystemExit(1) from exc

    if output is None:
        click.echo(result.json_text)

    if verbose:
        for line in result.diagnostics:
            click.echo(f"[collect-skills] {line}", err=True)
        for warning in result.warnings:
            click.echo(f"Warning: {warning}", err=True)


if __name__ == "__main__":
    main()
