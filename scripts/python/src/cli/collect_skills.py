"""Thin Click CLI adapter for collect-skills catalog discovery."""

from __future__ import annotations

from pathlib import Path
from typing import Final

import click

from cli.runtime import CONTEXT_SETTINGS, ExitCode, emit_error_and_exit
from lib.fs import atomic_write_text
from lib.skill_catalog import CatalogDiscoveryError, SkillClass, collect_skills

VALID_CLASS_NAMES: Final[tuple[str, ...]] = tuple(member.value for member in SkillClass)
_DIR_PATH = click.Path(
    file_okay=False,
    dir_okay=True,
    readable=True,
    path_type=Path,
)
# Omit writable=True so Click does not reject output paths under not-yet-created
# parent directories that atomic_write_text creates safely.
_OUT_PATH = click.Path(
    file_okay=True,
    dir_okay=False,
    path_type=Path,
)


def _default_config_dir() -> Path:
    return Path.home() / ".config" / "opencode"


@click.command(name="collect-skills", context_settings=CONTEXT_SETTINGS)
@click.option(
    "--project-root",
    type=_DIR_PATH,
    default=Path.cwd,
    show_default="current directory",
    help="Project root directory.",
)
@click.option(
    "--config-dir",
    type=_DIR_PATH,
    default=_default_config_dir,
    show_default="~/.config/opencode",
    help="Global configuration directory.",
)
@click.option(
    "--extra-paths",
    type=_DIR_PATH,
    multiple=True,
    default=(),
    help="Additional scan directories (repeatable).",
)
@click.option(
    "--include-archive",
    is_flag=True,
    default=False,
    help="Include archive/ directories in skill discovery.",
)
@click.option(
    "--no-config-sources",
    is_flag=True,
    default=False,
    help="Skip local skill paths declared in opencode.json(c) files.",
)
@click.option(
    "--class",
    "class_filters",
    type=click.Choice(VALID_CLASS_NAMES),
    multiple=True,
    default=(),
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
    type=_OUT_PATH,
    default=None,
    help="Write JSON output to file instead of stdout.",
)
def main(
    project_root: Path,
    config_dir: Path,
    extra_paths: tuple[Path, ...],
    include_archive: bool,
    no_config_sources: bool,
    class_filters: tuple[str, ...],
    verbose: bool,
    output: Path | None,
) -> None:
    """Discover OpenCode skills and emit a deduplicated JSON catalog."""
    try:
        result = collect_skills(
            project_root=project_root,
            config_dir=config_dir,
            extra_paths=extra_paths,
            include_archive=include_archive,
            include_config_sources=not no_config_sources,
            class_filters=class_filters,
        )
        if output is not None:
            atomic_write_text(output, f"{result.json_text}\n")
    except (CatalogDiscoveryError, OSError) as exc:
        emit_error_and_exit(exc, ExitCode.FAILURE, cause=exc)

    if output is None:
        click.echo(result.json_text)

    if verbose:
        for line in result.diagnostics:
            click.echo(f"[collect-skills] {line}", err=True)
        for warning in result.warnings:
            click.echo(f"Warning: {warning}", err=True)


if __name__ == "__main__":
    main()
