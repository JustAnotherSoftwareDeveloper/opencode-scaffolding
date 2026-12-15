"""CLI entry point for validate-task-structure."""

from __future__ import annotations

import json
from pathlib import Path
from typing import NoReturn

import click

from lib.shared import load_schema
from lib.task_packets import auto_fix_task_structure, validate


def _fail(message: str, code: int) -> NoReturn:
    click.echo(f"Error: {message}", err=True)
    raise SystemExit(code)


@click.command(name="validate-task-structure")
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
    if state_file and (stdin or file_path):
        _fail(
            "--state-file is mutually exclusive with file_path and --stdin.", 2
        )
    if stdin and file_path:
        _fail("specify either a file path or --stdin, not both.", 2)
    if not state_file and not stdin and file_path is None:
        _fail("provide a file path, --stdin, or --state-file.", 2)
    if auto_fix and not state_file:
        _fail("--auto-fix requires --state-file.", 2)

    try:
        schema_dict = load_schema(Path(schema))
    except Exception as exc:
        _fail(f"failed to load schema: {exc}", 3)

    if auto_fix:
        assert state_file is not None
        try:
            fix_result = auto_fix_task_structure(Path(state_file), schema_dict)
        except Exception as exc:
            _fail(f"auto-fix failed: {exc}", 2)
        click.echo(json.dumps(fix_result))
        if not fix_result.get("valid"):
            raise SystemExit(1)
        return

    try:
        if state_file:
            raw = Path(state_file).read_text(encoding="utf-8")
        elif stdin:
            raw = click.get_text_stream("stdin").read()
        else:
            assert file_path is not None
            raw = Path(file_path).read_text(encoding="utf-8")
    except Exception as exc:
        _fail(f"failed to read input: {exc}", 3)

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        _fail(f"invalid JSON input: {exc}", 2)

    valid, errors = validate(parsed, schema_dict)
    if valid:
        click.echo(json.dumps({"valid": True}))
    else:
        click.echo(json.dumps({"valid": False, "errors": errors}))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
