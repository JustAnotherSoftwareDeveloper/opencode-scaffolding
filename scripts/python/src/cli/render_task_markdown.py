"""CLI entry point for render-task-markdown."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import click

from cli.runtime import CONTEXT_SETTINGS, ExitCode, emit_error_and_exit
from lib.fs import FileReadError, is_within, read_utf8_text
from lib.task_packets import (
    RenderValidationError,
    TaskPacketSchemaError,
    render_task_markdown,
)


def _require_local_output(path: Path, resolved_cwd: Path) -> None:
    if not is_within(path, resolved_cwd):
        raise ValueError("--output must be within the current working directory")


def _read_json(input_file: Path) -> dict[str, object]:
    data: object = json.loads(read_utf8_text(input_file))
    if not isinstance(data, dict):
        raise RenderValidationError("input JSON must be an object")
    return cast("dict[str, object]", data)


@click.command(name="render-task-markdown", context_settings=CONTEXT_SETTINGS)
@click.option(
    "--input",
    "input_file",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    required=True,
    help="Validated canonical task-packet JSON input file.",
)
@click.option(
    "--output",
    "output_file",
    type=click.Path(dir_okay=False, path_type=Path, resolve_path=True),
    required=True,
    help="Destination Markdown file inside the current working directory.",
)
@click.option(
    "--overwrite",
    is_flag=True,
    help="Atomically replace an existing output after a bounded plan edit.",
)
def main(input_file: Path, output_file: Path, overwrite: bool) -> None:
    """Render validated INPUT task JSON as OUTPUT Markdown."""
    # Resolve CWD symlinks so containment matches Click's resolve_path=True output.
    resolved_cwd = Path.cwd().resolve()
    try:
        _require_local_output(output_file, resolved_cwd)
        data = _read_json(input_file)
        result = render_task_markdown(data, output_file, overwrite=overwrite)
    except (OSError, FileReadError, TaskPacketSchemaError) as exc:
        emit_error_and_exit(exc, ExitCode.ENVIRONMENT, cause=exc)
    except (ValueError, json.JSONDecodeError, RenderValidationError) as exc:
        emit_error_and_exit(exc, ExitCode.USAGE, cause=exc)
    click.echo(str(result.resolve().relative_to(resolved_cwd)))


if __name__ == "__main__":
    main()
