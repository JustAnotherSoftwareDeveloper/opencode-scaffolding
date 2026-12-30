# CLI Contract

Thin Click adapter contracts, `cli.runtime` exit-code handling, stdout/stderr purity,
and a compliant capability + CLI example for `scripts/python/`.

For general `clig.dev` CLI design (`NO_COLOR`, `TERM=dumb`, TTY detection, help
ergonomics, signal handling), consult
`python-architecture-guide -> reference/cli-architecture.md`.

## Thin Click Adapter Rules

Keep one small file per CLI under `src/cli/<snake_name>.py` (target ≤ 80–120 lines):

- **Shared CLI transport in `src/cli/runtime.py`:** Use `ExitCode(IntEnum)` (`SUCCESS=0`,
  `FAILURE=1`, `USAGE=2`, `ENVIRONMENT=3`, `INTERRUPTED=130`), `CONTEXT_SETTINGS`
  (`-h`/`--help`), `format_error`, and `format_json` (strict JSON without silent
  `default=str` coercion) instead of duplicating exit-code literals or formatting.
- **Typed paths and choices:** Pass `path_type=Path` to `click.Path(...)` and use
  `click.Choice([...])` for fixed string options.
- **Testable stdin:** Read stdin via `click.get_text_stream("stdin").read()` so
  `CliRunner.invoke(main, ..., input="...")` works deterministically.
- **Mutually exclusive flags:** Validate flag conflicts at the top of `main` and exit
  with `ExitCode.USAGE` (`2`) and an `Error:` diagnostic on stderr.
- **Explicit exception mapping:** Let `SystemExit` and `click.ClickException` propagate
  untouched. Catch only expected domain or I/O exceptions, emit `format_error(exc)` to
  stderr, and `raise SystemExit(int(code)) from exc`. Catch `KeyboardInterrupt` at the
  CLI boundary and exit `ExitCode.INTERRUPTED` (`130`).
- **Facade imports only:** Import from `lib.<capability>` (never private submodules).

## Stdout Purity And Exit Codes

- **Stdout:** Emit only the machine-readable payload (canonical JSON, a resolved path,
  or an explicit line/NUL-delimited stream). Never emit logs, banners, or tracebacks to
  stdout.
- **Stderr:** Emit `Error: <detail>` diagnostics, warnings, and opt-in `--verbose`
  progress with `click.echo(..., err=True)`.
- **Exit codes (`ExitCode`):**
  - `0` (`SUCCESS`) — Command succeeded; primary output written to stdout (and `--help`).
  - `1` (`FAILURE`) — Validation rule failure, domain failure, or unreadable/corrupt data.
  - `2` (`USAGE`) — Usage error, malformed input, flag conflict, or blocked input.
  - `3` (`ENVIRONMENT`) — Environment/I/O setup error (missing schema or OS write error).
  - `130` (`INTERRUPTED`) — Interrupted via `SIGINT` / `KeyboardInterrupt`.

## Keeping Adapters Clean For 100% Unit Branch Coverage

`CliRunner` tests are classified as `integration` and do not count toward the 100% `unit`
coverage gate. Keep `src/cli/<snake_name>.py` simple and branch-testable in unit tests:

- Keep all non-trivial parsing, boundary validation, and domain logic inside `src/lib/`.
- Invoke `main.callback(...)` (or a small helper) directly in `@pytest.mark.unit` tests
  with real library calls on `tmp_path` or verified fakes to cover every CLI branch and
  exception-to-exit mapping without mocking away the unit under test.
- Keep `if __name__ == "__main__":` as the sole bottom guard (excluded in
  `pyproject.toml` via `exclude_also`).

## Compliant Capability Package And Thin CLI Example

This example follows the full Python skill family: 88-character Google docstrings,
`D400`/`D401`/`D404`, strict Pyright, Pydantic v2 edge serialization or frozen slotted
dataclasses, PEP 561 `as` re-exports, and `cli.runtime`.

Errors (`src/lib/text_metrics/errors.py`):

```python
"""Domain exceptions for the text metrics capability."""

from __future__ import annotations

from typing import TYPE_CHECKING

from lib.errors import OpenCodeScriptError

if TYPE_CHECKING:
    from pathlib import Path


class InvalidTextFileError(OpenCodeScriptError):
    """Raised when an input path is not a readable UTF-8 regular file.

    Attributes:
        path: Input file path that failed validation or reading.
    """

    def __init__(self, path: Path, reason: str) -> None:
        """Initialize an invalid text file error.

        Args:
            path: Input file path that could not be processed.
            reason: Human-readable explanation of the failure.
        """
        super().__init__(f"{path}: {reason}")
        self.path = path
```

Domain models (`src/lib/text_metrics/models.py`):

```python
"""Immutable domain models for text metrics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path


@dataclass(frozen=True, slots=True, kw_only=True)
class WordStats:
    """Deterministic word and line counts for one UTF-8 regular file.

    Attributes:
        path: Resolved absolute path to the analyzed file.
        words: Whitespace-delimited token count.
        lines: Line count produced by str.splitlines().
    """

    path: Path
    words: int
    lines: int
```

Core logic (`src/lib/text_metrics/analyze.py`):

```python
"""Deterministic word and line analysis for UTF-8 files."""

from __future__ import annotations

from typing import TYPE_CHECKING

from lib.fs import FileReadError, read_utf8_text

from .errors import InvalidTextFileError
from .models import WordStats

if TYPE_CHECKING:
    from pathlib import Path


def analyze_file(path: Path) -> WordStats:
    """Compute deterministic word and line counts for a UTF-8 regular file.

    Args:
        path: Target file path to read and analyze.

    Returns:
        Frozen statistics containing resolved path, word count, and line count.

    Raises:
        InvalidTextFileError: If the path cannot be read as UTF-8 text.
    """
    try:
        text = read_utf8_text(path)
    except FileReadError as exc:
        raise InvalidTextFileError(path, str(exc)) from exc

    return WordStats(
        path=path.resolve(),
        words=len(text.split()),
        lines=len(text.splitlines()),
    )
```

Public facade (`src/lib/text_metrics/__init__.py`):

```python
"""Text metrics capability for deterministic UTF-8 word and line analysis.

Exports WordStats as an immutable model, analyze_file as the analysis entry point, and
InvalidTextFileError as the capability domain exception.
"""

from __future__ import annotations

from .analyze import analyze_file as analyze_file
from .errors import InvalidTextFileError as InvalidTextFileError
from .models import WordStats as WordStats

__all__ = ["InvalidTextFileError", "WordStats", "analyze_file"]
```

Thin Click adapter (`src/cli/word_stats.py`):

```python
"""CLI adapter for word-stats deterministic text metrics."""

from __future__ import annotations

from pathlib import Path

import click

from cli.runtime import CONTEXT_SETTINGS, ExitCode, format_error, format_json
from lib.text_metrics import InvalidTextFileError, analyze_file


@click.command(name="word-stats", context_settings=CONTEXT_SETTINGS)
@click.argument(
    "input_path",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["json", "text"]),
    default="json",
    show_default=True,
    help="Output format written to stdout.",
)
@click.option("--verbose", is_flag=True, default=False, help="Log progress to stderr.")
def main(input_path: Path, output_format: str, verbose: bool) -> None:
    """Compute word and line counts for INPUT_PATH."""
    if verbose:
        click.echo(f"Inspecting: {input_path}", err=True)

    try:
        stats = analyze_file(input_path)
    except InvalidTextFileError as exc:
        click.echo(format_error(exc), err=True)
        raise SystemExit(int(ExitCode.FAILURE)) from exc

    if output_format == "json":
        payload = {
            "path": str(stats.path),
            "words": stats.words,
            "lines": stats.lines,
        }
        click.echo(format_json(payload, sort_keys=True))
    else:
        click.echo(f"words={stats.words} lines={stats.lines}")


if __name__ == "__main__":
    main()
```
