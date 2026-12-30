"""CLI entry point for validate-task-structure."""

from __future__ import annotations

from pathlib import Path
from typing import TextIO

import click

from cli.runtime import (
    CONTEXT_SETTINGS,
    ExitCode,
    emit_error_and_exit,
    format_json,
    interrupt_boundary,
)
from lib.task_packets import ValidationStatus, run_validate_task_structure

_EXISTING_FILE = click.Path(exists=True, dir_okay=False, readable=True, path_type=Path)
_EPILOG = (
    "\b\nExamples:\n"
    "  validate-task-structure --schema schemas/task-packet.schema.json tasks.json\n"
    "  validate-task-structure --schema schemas/task-packet.schema.json "
    "--auto-fix --state-file tasks.json"
)


def _read_stdin_text(stdin_stream: TextIO | None) -> str:
    stream = (
        stdin_stream if stdin_stream is not None else click.get_text_stream("stdin")
    )
    try:
        return stream.read()
    except (OSError, UnicodeDecodeError) as exc:
        emit_error_and_exit(
            f"failed to read input: {exc}", ExitCode.ENVIRONMENT, cause=exc
        )


def run_validate_task_structure_cmd(
    *,
    file_path: Path | None,
    stdin: bool,
    state_file: Path | None,
    auto_fix: bool,
    schema: Path,
    stdin_stream: TextIO | None = None,
) -> None:
    """Run validate-task-structure with shared error, exit, and interrupt mapping.

    Raises:
        SystemExit: On validation failure (1), usage error (2), environment error
            (3), or interrupt (130).
    """
    with interrupt_boundary():
        stdin_text = (
            _read_stdin_text(stdin_stream)
            if stdin and state_file is None and file_path is None
            else ("" if stdin else None)
        )
        outcome = run_validate_task_structure(
            schema_path=schema,
            file_path=file_path,
            state_file=state_file,
            stdin_text=stdin_text,
            auto_fix_enabled=auto_fix,
        )

    if outcome.status is ValidationStatus.USAGE_ERROR:
        emit_error_and_exit(outcome.error_message, ExitCode.USAGE)
    if outcome.status is ValidationStatus.ENVIRONMENT_ERROR:
        emit_error_and_exit(outcome.error_message, ExitCode.ENVIRONMENT)
    click.echo(format_json(outcome.payload))
    if outcome.status is ValidationStatus.INVALID:
        raise SystemExit(int(ExitCode.FAILURE))


@click.command(
    name="validate-task-structure", context_settings=CONTEXT_SETTINGS, epilog=_EPILOG
)
@click.argument("file_path", type=_EXISTING_FILE, required=False)
@click.option(
    "--stdin", is_flag=True, help="Read canonical task-packet JSON from stdin."
)
@click.option(
    "--state-file",
    type=_EXISTING_FILE,
    required=False,
    help="Canonical task-packet state file (mutually exclusive with args).",
)
@click.option(
    "--auto-fix",
    is_flag=True,
    help="Auto-fix skills-only structural errors (requires --state-file).",
)
@click.option(
    "--schema",
    type=_EXISTING_FILE,
    required=True,
    help="Path to the task-packet JSON Schema file.",
)
def main(
    file_path: Path | None,
    stdin: bool,
    state_file: Path | None,
    auto_fix: bool,
    schema: Path,
) -> None:
    """Validate canonical task-packet roots against a JSON Schema."""
    run_validate_task_structure_cmd(
        file_path=file_path,
        stdin=stdin,
        state_file=state_file,
        auto_fix=auto_fix,
        schema=schema,
    )


if __name__ == "__main__":
    main()
