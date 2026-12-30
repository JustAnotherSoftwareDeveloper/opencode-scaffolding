"""CLI entry point for init-task-packet."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import click

from cli.runtime import CONTEXT_SETTINGS, ExitCode, emit_error_and_exit
from lib.task_packets import (
    InvalidTaskPacketError,
    TaskPacketSchemaError,
    initialize_task_packet,
)


@click.command(name="init-task-packet", context_settings=CONTEXT_SETTINGS)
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
    if output_dir is not None and output_file is not None:
        emit_error_and_exit(
            "--output-dir and --output-file are mutually exclusive",
            ExitCode.USAGE,
        )

    try:
        raw = click.get_text_stream("stdin").read()
    except OSError as exc:
        emit_error_and_exit(
            f"reading stdin: {exc}",
            ExitCode.ENVIRONMENT,
            cause=exc,
        )

    try:
        data: object = json.loads(raw)
    except json.JSONDecodeError as exc:
        emit_error_and_exit(
            f"stdin is not valid JSON: {exc}",
            ExitCode.USAGE,
            cause=exc,
        )

    if not isinstance(data, dict):
        emit_error_and_exit("stdin JSON must be an object", ExitCode.USAGE)

    packet = cast("dict[str, object]", data)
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


if __name__ == "__main__":
    main()
