"""Shared CLI transport primitives for OpenCode Python Click entry points."""

from __future__ import annotations

import json
from contextlib import contextmanager
from enum import IntEnum, StrEnum
from typing import TYPE_CHECKING, Final, NoReturn

import click

if TYPE_CHECKING:
    from collections.abc import Generator

CONTEXT_SETTINGS: Final[dict[str, object]] = {
    "help_option_names": ["-h", "--help"],
}


class ExitCode(IntEnum):
    """Canonical process exit codes shared across OpenCode Python CLIs."""

    SUCCESS = 0
    FAILURE = 1
    USAGE = 2
    ENVIRONMENT = 3
    INTERRUPTED = 130


class OutputFormat(StrEnum):
    """Standard machine and human output format selections for CLI commands."""

    JSON = "json"
    TEXT = "text"


def format_error(detail: object) -> str:
    """Format an error message with the canonical `Error:` stderr prefix.

    Args:
        detail: Exception or message describing the failure.

    Returns:
        Formatted error line beginning with `Error: `.
    """
    return f"Error: {detail}"


def format_json(
    data: object,
    *,
    indent: int | None = None,
    sort_keys: bool = False,
) -> str:
    """Serialize a JSON-native payload strictly without silent type coercion.

    Args:
        data: JSON-serializable object to encode.
        indent: Optional indentation level for pretty-printed JSON.
        sort_keys: Whether to sort mapping keys alphabetically.

    Returns:
        Encoded JSON string using UTF-8 characters directly.
    """
    return json.dumps(
        data,
        indent=indent,
        sort_keys=sort_keys,
        ensure_ascii=False,
    )


def emit_error_and_exit(
    detail: object,
    code: ExitCode,
    *,
    cause: BaseException | None = None,
) -> NoReturn:
    """Emit a formatted `Error:` line to stderr and exit with the given ExitCode.

    Args:
        detail: Exception or message to display on stderr.
        code: Process exit status code to raise.
        cause: Optional originating exception preserved in the traceback chain.

    Raises:
        SystemExit: Always raised with the integer value of code.
    """
    click.echo(format_error(detail), err=True)
    if cause is not None:
        raise SystemExit(int(code)) from cause
    raise SystemExit(int(code))


@contextmanager
def interrupt_boundary() -> Generator[None]:
    """Convert KeyboardInterrupt into an ExitCode.INTERRUPTED exit.

    Yields:
        Control to the wrapped CLI execution block.
    """
    try:
        yield
    except KeyboardInterrupt as exc:
        emit_error_and_exit("interrupted", ExitCode.INTERRUPTED, cause=exc)
