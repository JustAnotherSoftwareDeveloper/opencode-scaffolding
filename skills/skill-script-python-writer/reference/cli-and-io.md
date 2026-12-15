# CLI And I/O Contract

Click adapter conventions, stdout/stderr purity, exit-code semantics, and a verified
end-to-end example for `scripts/python/`.

## Click Design Rules

- **Arguments vs. options:** Use `@click.argument()` for required positional inputs; use
  `@click.option()` for optional modifiers, flags, or named inputs with defaults.
- **Typed paths and enums:** Pass `path_type=Path` to `click.Path(...)` so Click hands
  the callback a `pathlib.Path` directly (e.g.,
  `click.Path(exists=True, dir_okay=False, path_type=Path)`). Use `click.Choice([...])`
  for fixed enum options.
- **Testable stdin:** Read stdin via `click.get_text_stream("stdin").read()` (not raw
  `sys.stdin`), so `CliRunner.invoke(main, ..., input="...")` works seamlessly.
- **Mutually exclusive flags:** Validate flag conflicts explicitly at the top of `main`
  and exit `2` with an `Error:` diagnostic on stderr.
- **Never swallow Click exits:** Let `SystemExit` and `click.ClickException` propagate
  untouched. Catch only expected domain or I/O exceptions, emit a clean `Error:` line
  to stderr, and `raise SystemExit(code) from exc`.

## Stdout Purity And Exit Codes

- **Stdout:** Emit only the machine-readable result (a single JSON object/array, a
  resolved path, or an explicit line/NUL-delimited stream). Never write debug text,
  progress banners, or Python tracebacks to stdout.
- **Stderr:** Write all errors (`Error: <detail>`), warnings, and `--verbose` progress
  messages with `click.echo(..., err=True)`.
- **Exit codes:**
  - `0` — Success; primary result written to stdout (also `--help`).
  - `1` — Runtime failure, validation rule failure, or unreadable/corrupt data.
  - `2` — Usage error, malformed input, or invalid option/argument (matches Click's
    built-in usage exit code).
  - `3` — Environment error (missing external binary, missing schema/config, OS I/O
    setup failure).

## Keeping The Adapter Testable For 100% Unit Coverage

In `scripts/python/`, `CliRunner` tests are classified as `integration` and do not count
toward the 100% `unit` line-coverage gate. To hit 100% unit coverage cleanly on `src/cli/`
modules without awkward hacks:

- Keep all non-trivial logic in pure `src/lib/` functions.
- In `src/cli/<name>.py`, either delegate directly to a thin `run_<name>(...)` function
  or invoke `main.callback(...)` directly in `@pytest.mark.unit` tests (which bypasses
  Click's CLI invocation layer while exercising every branch in `main`).
- Keep `if __name__ == "__main__":  # pragma: no cover` on the bottom guard only.

## Verified Reference Example

This example passes `ruff format`, `ruff check` (including 80-char `E501` and `D400`),
and `pyright` in `standard` mode.

Core module (`src/lib/word_stats/core.py`):

```python
"""Deterministic word-count analysis for UTF-8 text files."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


class InvalidTextFileError(ValueError):
    """Raised when an input path is not a readable UTF-8 file."""


@dataclass(frozen=True)
class WordStats:
    """Structured token counts for one text file."""

    path: str
    words: int
    lines: int

    def to_dict(self) -> dict[str, object]:
        """Serialize statistics to a JSON-compatible dict."""
        return {
            "path": self.path,
            "words": self.words,
            "lines": self.lines,
        }


def analyze_file(path: Path, *, encoding: str = "utf-8") -> WordStats:
    """Read *path* and compute deterministic word and line counts."""
    if not path.is_file():
        raise InvalidTextFileError(f"Not a regular file: {path}")
    try:
        text = path.read_text(encoding=encoding)
    except (OSError, UnicodeDecodeError) as exc:
        raise InvalidTextFileError(f"Cannot read {path}: {exc}") from exc

    words = len(text.split())
    lines = len(text.splitlines())
    return WordStats(path=str(path.resolve()), words=words, lines=lines)
```

Thin CLI adapter (`src/cli/word_stats.py`):

```python
"""CLI entry point for word-stats — report deterministic text metrics.

Invoke with:
  uv run --directory scripts/python word-stats <input-path> [--format json|text]

Exit codes:
  0 -- Success, metrics written to stdout.
  1 -- Unreadable or invalid input file.
  2 -- Usage or argument error.
"""

from __future__ import annotations

import json
from pathlib import Path

import click

from lib.word_stats.core import InvalidTextFileError, analyze_file


@click.command(name="word-stats")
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
@click.option(
    "--verbose",
    is_flag=True,
    default=False,
    help="Emit progress diagnostics to stderr.",
)
def main(input_path: Path, output_format: str, verbose: bool) -> None:
    """Compute word and line counts for INPUT_PATH."""
    if verbose:
        click.echo(f"Inspecting: {input_path}", err=True)

    try:
        stats = analyze_file(input_path)
    except InvalidTextFileError as exc:
        click.echo(f"Error: {exc}", err=True)
        raise SystemExit(1) from exc

    if output_format == "json":
        click.echo(json.dumps(stats.to_dict(), sort_keys=True))
    else:
        click.echo(f"words={stats.words} lines={stats.lines}")


if __name__ == "__main__":  # pragma: no cover
    main()
```
