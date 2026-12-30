"""Shared CLI transport primitives for OpenCode Python Click entry points."""

from __future__ import annotations

import json
from contextlib import contextmanager
from enum import IntEnum, StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Final, NoReturn, override

import click

if TYPE_CHECKING:
    import os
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


class NonEmptyPath(click.Path):
    """Click Path type rejecting blank strings before Path normalization."""

    def __init__(
        self,
        *,
        empty_message: str,
        file_okay: bool = True,
        dir_okay: bool = True,
        path_type: type[Path] = Path,
    ) -> None:
        """Initialize path constraints and the empty-input error message."""
        super().__init__(file_okay=file_okay, dir_okay=dir_okay, path_type=path_type)
        self._empty_message = empty_message

    @override
    def convert(
        self,
        value: str | os.PathLike[str],
        param: click.Parameter | None,
        ctx: click.Context | None,
    ) -> str | bytes | os.PathLike[str]:
        """Reject empty or whitespace-only strings with ExitCode.USAGE.

        Returns:
            Converted path value from `click.Path.convert`.
        """
        if isinstance(value, str) and not value.strip():
            emit_error_and_exit(self._empty_message, ExitCode.USAGE)
        return super().convert(value, param, ctx)


def format_error(detail: object) -> str:
    """Format an error detail with the canonical `Error:` stderr prefix.

    Returns:
        Formatted error line beginning with `Error: `.
    """
    return f"Error: {detail}"


def format_json(
    data: object, *, indent: int | None = None, sort_keys: bool = False
) -> str:
    """Serialize a JSON-native payload strictly using UTF-8 characters.

    Returns:
        Encoded JSON string.
    """
    return json.dumps(data, indent=indent, sort_keys=sort_keys, ensure_ascii=False)


def emit_error_and_exit(
    detail: object, code: ExitCode, *, cause: BaseException | None = None
) -> NoReturn:
    """Emit a formatted `Error:` line to stderr and exit with code.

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
