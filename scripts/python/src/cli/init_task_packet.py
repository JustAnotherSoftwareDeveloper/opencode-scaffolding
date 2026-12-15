"""CLI entry point for init-task-packet."""

from __future__ import annotations

import json
from pathlib import Path

import click

from lib.task_packets import (
    InvalidTaskPacketError,
    TaskPacketSchemaError,
    initialize_task_packet,
)


@click.command(name="init-task-packet")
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
        click.echo(
            "Error: --output-dir and --output-file are mutually exclusive",
            err=True,
        )
        raise SystemExit(2)

    try:
        raw = click.get_text_stream("stdin").read()
    except OSError as exc:
        click.echo(f"Error: reading stdin: {exc}", err=True)
        raise SystemExit(3) from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        click.echo(f"Error: stdin is not valid JSON: {exc}", err=True)
        raise SystemExit(2) from exc

    if not isinstance(data, dict):
        click.echo("Error: stdin JSON must be an object", err=True)
        raise SystemExit(2)

    try:
        destination = (
            initialize_task_packet(data, output_file=output_file)
            if output_file is not None
            else initialize_task_packet(data, output_dir or Path(".tasks"))
        )
    except InvalidTaskPacketError as exc:
        click.echo(f"Error: {exc}", err=True)
        raise SystemExit(2) from exc
    except (OSError, TaskPacketSchemaError) as exc:
        click.echo(f"Error: {exc}", err=True)
        raise SystemExit(3) from exc

    click.echo(str(destination))


if __name__ == "__main__":
    main()
