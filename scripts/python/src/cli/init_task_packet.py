"""CLI entry point for init-task-packet."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TextIO

import click

from cli.runtime import (
    CONTEXT_SETTINGS,
    ExitCode,
    emit_error_and_exit,
    interrupt_boundary,
)
from lib.task_packets import (
    InvalidTaskPacketError,
    TaskPacketSchemaError,
    initialize_task_packet,
)

_EPILOG = (
    "\b\nExamples:\n"
    "  init-task-packet --output-dir .tasks < packet.json\n"
    "  init-task-packet --output-file .plans/tasks.json < packet.json"
)


def _require_object(value: object) -> None:
    if not isinstance(value, dict):
        emit_error_and_exit("stdin JSON must be an object", ExitCode.USAGE)


def run_init_task_packet(
    output_dir: Path | None,
    output_file: Path | None,
    *,
    stdin_stream: TextIO | None = None,
) -> None:
    """Read, validate, and atomically publish a task packet from stdin.

    Args:
        output_dir: Directory for `<epoch-ms>-<slug>.json` output.
        output_file: Exact destination JSON file path.
        stdin_stream: Injectable text stream defaulting to Click stdin.
    """
    with interrupt_boundary():
        if output_dir is not None and output_file is not None:
            emit_error_and_exit(
                "--output-dir and --output-file are mutually exclusive",
                ExitCode.USAGE,
            )

        stream = (
            stdin_stream if stdin_stream is not None else click.get_text_stream("stdin")
        )
        try:
            raw = stream.read()
        except OSError as exc:
            emit_error_and_exit(
                f"reading stdin: {exc}",
                ExitCode.ENVIRONMENT,
                cause=exc,
            )

        try:
            packet: object = json.loads(raw)
        except json.JSONDecodeError as exc:
            emit_error_and_exit(
                f"stdin is not valid JSON: {exc}",
                ExitCode.USAGE,
                cause=exc,
            )
        _require_object(packet)

        try:
            destination = (
                initialize_task_packet(packet, output_file=output_file)
                if output_file is not None
                else initialize_task_packet(packet, output_dir or Path(".tasks"))
            )
        except InvalidTaskPacketError as exc:
            emit_error_and_exit(exc, ExitCode.USAGE, cause=exc)
        except (OSError, TaskPacketSchemaError) as exc:
            emit_error_and_exit(exc, ExitCode.ENVIRONMENT, cause=exc)

    click.echo(str(destination))


@click.command(
    name="init-task-packet", context_settings=CONTEXT_SETTINGS, epilog=_EPILOG
)
@click.option(
    "--output-dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=None,
    help="Directory to write <epoch-ms>-<slug>.json (default: .tasks).",
)
@click.option(
    "--output-file",
    type=click.Path(dir_okay=False, path_type=Path),
    default=None,
    help="Exact destination JSON path (mutually exclusive with --output-dir).",
)
def main(output_dir: Path | None, output_file: Path | None) -> None:
    """Atomically publish a canonical task packet read from stdin."""
    run_init_task_packet(output_dir, output_file)


if __name__ == "__main__":
    main()
