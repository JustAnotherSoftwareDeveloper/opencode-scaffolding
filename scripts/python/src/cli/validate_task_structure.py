"""CLI entry point for validate-task-structure."""

from __future__ import annotations

import json
from pathlib import Path

import click

from cli.runtime import CONTEXT_SETTINGS, ExitCode, emit_error_and_exit, format_json
from lib.fs import FileReadError, read_utf8_text
from lib.json_schema import SchemaError, load_schema
from lib.task_packets import auto_fix_task_structure, validate


@click.command(name="validate-task-structure", context_settings=CONTEXT_SETTINGS)
@click.argument(
    "file_path",
    type=click.Path(exists=True, dir_okay=False, readable=True),
    required=False,
)
@click.option(
    "--stdin",
    is_flag=True,
    default=False,
    help="Read canonical task-packet JSON from stdin.",
)
@click.option(
    "--state-file",
    type=click.Path(exists=True, dir_okay=False, readable=True),
    required=False,
    help="Canonical task-packet state file (mutually exclusive with args).",
)
@click.option(
    "--auto-fix",
    is_flag=True,
    default=False,
    help="Auto-fix skills-only structural errors (requires --state-file).",
)
@click.option(
    "--schema",
    type=click.Path(exists=True, dir_okay=False, readable=True),
    required=True,
    help="Path to the task-packet JSON Schema file.",
)
def main(
    file_path: str | None,
    stdin: bool,
    state_file: str | None,
    auto_fix: bool,
    schema: str,
) -> None:
    """Validate canonical task-packet roots against a JSON Schema."""
    if state_file is not None and (stdin or file_path is not None):
        emit_error_and_exit(
            "--state-file is mutually exclusive with file_path and --stdin.",
            ExitCode.USAGE,
        )
    if stdin and file_path is not None:
        emit_error_and_exit(
            "specify either a file path or --stdin, not both.",
            ExitCode.USAGE,
        )
    if state_file is None and not stdin and file_path is None:
        emit_error_and_exit(
            "provide a file path, --stdin, or --state-file.",
            ExitCode.USAGE,
        )
    if auto_fix and state_file is None:
        emit_error_and_exit(
            "--auto-fix requires --state-file.",
            ExitCode.USAGE,
        )

    try:
        schema_dict = load_schema(Path(schema))
    except (SchemaError, OSError) as exc:
        emit_error_and_exit(
            f"failed to load schema: {exc}",
            ExitCode.ENVIRONMENT,
            cause=exc,
        )

    if auto_fix and state_file is not None:
        try:
            fix_result = auto_fix_task_structure(Path(state_file), schema_dict)
        except json.JSONDecodeError as exc:
            emit_error_and_exit(
                f"auto-fix failed: {exc}",
                ExitCode.USAGE,
                cause=exc,
            )
        except (FileReadError, SchemaError, OSError) as exc:
            emit_error_and_exit(
                f"auto-fix failed: {exc}",
                ExitCode.ENVIRONMENT,
                cause=exc,
            )
        click.echo(format_json(fix_result.to_payload()))
        if not fix_result.valid:
            raise SystemExit(int(ExitCode.FAILURE))
        return

    try:
        if state_file is not None:
            raw = read_utf8_text(Path(state_file))
        elif file_path is not None:
            raw = read_utf8_text(Path(file_path))
        else:
            raw = click.get_text_stream("stdin").read()
    except (FileReadError, OSError, UnicodeDecodeError) as exc:
        emit_error_and_exit(
            f"failed to read input: {exc}",
            ExitCode.ENVIRONMENT,
            cause=exc,
        )

    try:
        parsed: object = json.loads(raw)
    except json.JSONDecodeError as exc:
        emit_error_and_exit(
            f"invalid JSON input: {exc}",
            ExitCode.USAGE,
            cause=exc,
        )

    try:
        valid, errors = validate(parsed, schema_dict)
    except SchemaError as exc:
        emit_error_and_exit(
            f"failed to load schema: {exc}",
            ExitCode.ENVIRONMENT,
            cause=exc,
        )

    if valid:
        click.echo(format_json({"valid": True}))
    else:
        click.echo(format_json({"valid": False, "errors": errors}))
        raise SystemExit(int(ExitCode.FAILURE))


if __name__ == "__main__":
    main()
