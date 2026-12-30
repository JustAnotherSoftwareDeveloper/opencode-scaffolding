"""CLI entry point for render-task-markdown."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

import click

from cli.runtime import (
    CONTEXT_SETTINGS,
    ExitCode,
    emit_error_and_exit,
    interrupt_boundary,
)
from lib.fs import FileReadError, is_within, read_utf8_text, resolve_path
from lib.task_packets import (
    InvalidTaskPacketError,
    RenderValidationError,
    TaskPacketSchemaError,
    parse_task_packet_json,
    render_task_markdown,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from lib.task_packets import TaskPacket

_EPILOG = (
    "\b\nExamples:\n"
    "  render-task-markdown --input .plans/tasks.json --output .plans/tasks.md\n"
    "  render-task-markdown --input tasks.json --output tasks.md --overwrite"
)


def _read_packet(input_file: Path) -> TaskPacket:
    raw = read_utf8_text(input_file)
    parsed: object = json.loads(raw)
    if not isinstance(parsed, dict):
        raise RenderValidationError("input JSON must be an object")
    return parse_task_packet_json(raw)


def run_render_task_markdown(
    input_file: Path,
    output_file: Path,
    overwrite: bool,
    *,
    renderer: Callable[..., Path] = render_task_markdown,
) -> None:
    """Validate and render a task packet JSON file to Markdown within CWD."""
    with interrupt_boundary():
        try:
            # Resolve CWD symlinks so containment matches Click resolve_path=True.
            resolved_cwd = resolve_path(Path.cwd())
            if not is_within(output_file, resolved_cwd):
                emit_error_and_exit(
                    "--output must be within the current working directory",
                    ExitCode.USAGE,
                )
            packet = _read_packet(input_file)
            result = renderer(packet, output_file, overwrite=overwrite)
            relative_output = resolve_path(result).relative_to(resolved_cwd)
        except (OSError, FileReadError, TaskPacketSchemaError) as exc:
            emit_error_and_exit(exc, ExitCode.ENVIRONMENT, cause=exc)
        except (
            ValueError,
            json.JSONDecodeError,
            RenderValidationError,
            InvalidTaskPacketError,
        ) as exc:
            emit_error_and_exit(exc, ExitCode.USAGE, cause=exc)
    click.echo(str(relative_output))


@click.command(
    name="render-task-markdown", context_settings=CONTEXT_SETTINGS, epilog=_EPILOG
)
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
    run_render_task_markdown(input_file, output_file, overwrite)


if __name__ == "__main__":
    main()
