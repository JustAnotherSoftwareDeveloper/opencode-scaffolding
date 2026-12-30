"""Thin Click CLI adapter for collect-skills catalog discovery."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import click

from cli import runtime
from lib.fs import atomic_write_text
from lib.skill_catalog import CatalogDiscoveryError, SkillClass, collect_skills

if TYPE_CHECKING:
    from collections.abc import Callable

    from lib.skill_catalog import CollectionOutput

_DIR_PATH = click.Path(file_okay=False, dir_okay=True, readable=True, path_type=Path)
# Omit writable=True so atomic_write_text can create missing parent directories.
_OUT_PATH = click.Path(file_okay=True, dir_okay=False, path_type=Path)
_EPILOG = (
    "\b\nExamples:\n  collect-skills --project-root . --class operation\n"
    "  collect-skills --project-root . --no-config-sources -o skills.json"
)


def run_collect_skills(
    *,
    project_root: Path,
    config_dir: Path,
    extra_paths: tuple[Path, ...] = (),
    include_archive: bool = False,
    no_config_sources: bool = False,
    class_filters: tuple[str, ...] = (),
    verbose: bool = False,
    output: Path | None = None,
    collector: Callable[..., CollectionOutput] = collect_skills,
) -> None:
    """Execute collect-skills discovery with shared error and interrupt mapping."""
    with runtime.interrupt_boundary():
        try:
            result = collector(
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
            runtime.emit_error_and_exit(exc, runtime.ExitCode.FAILURE, cause=exc)

    if output is None:
        click.echo(result.json_text)
    if verbose:
        for line in result.diagnostics:
            click.echo(f"[collect-skills] {line}", err=True)
        for warning in result.warnings:
            click.echo(f"Warning: {warning}", err=True)


@click.command(
    name="collect-skills", context_settings=runtime.CONTEXT_SETTINGS, epilog=_EPILOG
)
@click.option(
    "--project-root",
    type=_DIR_PATH,
    default=Path.cwd,
    show_default="cwd",
    help="Project root.",
)
@click.option(
    "--config-dir",
    type=_DIR_PATH,
    default=lambda: Path.home() / ".config" / "opencode",
    show_default="~/.config/opencode",
    help="Global config dir.",
)
@click.option(
    "--extra-paths", type=_DIR_PATH, multiple=True, help="Extra scan dirs (repeatable)."
)
@click.option("--include-archive", is_flag=True, help="Include archive/ directories.")
@click.option("--no-config-sources", is_flag=True, help="Skip opencode.json(c) paths.")
@click.option(
    "--class",
    "class_filters",
    type=click.Choice([m.value for m in SkillClass]),
    multiple=True,
    help="Filter by SkillClass (repeatable).",
)
@click.option("--verbose", "-v", is_flag=True, help="Print diagnostics to stderr.")
@click.option("--output", "-o", type=_OUT_PATH, help="Write JSON output to file.")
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
    run_collect_skills(
        project_root=project_root,
        config_dir=config_dir,
        extra_paths=extra_paths,
        include_archive=include_archive,
        no_config_sources=no_config_sources,
        class_filters=class_filters,
        verbose=verbose,
        output=output,
    )


if __name__ == "__main__":
    main()
