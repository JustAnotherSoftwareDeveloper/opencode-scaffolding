# CLI Contract

Thin Click adapter rules, stdout/stderr purity, exit codes, unit-testable CLI wiring, and
a verified multi-file capability + thin CLI example for `scripts/python/`.

## Thin Click Adapter Rules

Keep one small file per CLI under `src/cli/<snake_name>.py` (target ≤ 80–120 lines):

- **Arguments vs. options:** Use `@click.argument()` for required positional inputs and
  `@click.option()` for optional modifiers, flags, or named inputs with defaults.
- **Typed paths and choices:** Pass `path_type=Path` to `click.Path(...)` so Click hands
  the callback a `pathlib.Path` directly (e.g.,
  `click.Path(exists=True, dir_okay=False, path_type=Path)`). Use `click.Choice([...])`
  for fixed enum options.
- **Testable stdin:** Read stdin via `click.get_text_stream("stdin").read()` (not raw
  `sys.stdin`) so `CliRunner.invoke(main, ..., input="...")` works cleanly.
- **Mutually exclusive flags:** Validate flag conflicts at the top of `main` and exit `2`
  with an `Error:` diagnostic on stderr.
- **Never swallow Click exits:** Let `SystemExit` and `click.ClickException` propagate
  untouched. Catch only expected domain or I/O exceptions, emit a clean `Error:` line to
  stderr, and `raise SystemExit(code) from exc`.
- **Import from capability facades:** Import from `lib.<capability>` (its `__init__.py`
  public surface), not from private internal submodules.

## Stdout Purity And Exit Codes

- **Stdout:** Emit only the machine-readable payload (a single JSON object/array, a
  resolved path, or an explicit line/NUL-delimited stream). Never write debug text,
  progress banners, or tracebacks to stdout.
- **Stderr:** Write all errors (`Error: <detail>`), warnings, and `--verbose` progress
  messages with `click.echo(..., err=True)`.
- **Exit codes:**
  - `0` — Success; primary result written to stdout (and `--help`).
  - `1` — Runtime failure, validation rule failure, or unreadable/corrupt data.
  - `2` — Usage error, malformed input, or invalid option/argument (matches Click).
  - `3` — Environment error (missing external binary, missing config/schema, OS setup
    failure).

## Keeping Adapters Clean For 100% Unit Coverage

`CliRunner` tests are classified as `integration` and do not count toward the 100% `unit`
coverage gate. Keep `src/cli/<snake_name>.py` trivially testable at 100% unit coverage:

- Keep all non-trivial parsing, validation, and computation inside `src/lib/<capability>/`.
- Invoke `main.callback(...)` (or a small extracted `run_<name>(...)` helper) directly in
  `@pytest.mark.unit` tests to exercise every option branch and exception-to-exit mapping
  with real library calls on `tmp_path` — never mock away the whole library just to tick
  lines.
- Keep `if __name__ == "__main__":` as a single bottom guard (globally excluded from
  coverage in `pyproject.toml`).

## Verified Capability Package + Thin CLI Example

This example passes `ruff format`, `ruff check` (80-char `E501`, `D400`), and `pyright`
(`standard`) while demonstrating a shared capability package consumed by a thin CLI.

Data models (`src/lib/text_metrics/models.py`):

```python
"""Data models and domain errors for text metrics."""

from __future__ import annotations

from dataclasses import dataclass


class InvalidTextFileError(ValueError):
    """Raised when an input path is not a readable UTF-8 regular file."""


@dataclass(frozen=True)
class WordStats:
    """Structured token counts for one UTF-8 text file."""

    path: str
    words: int
    lines: int

    def to_dict(self) -> dict[str, object]:
        """Serialize statistics to a JSON-compatible mapping."""
        return {
            "path": self.path,
            "words": self.words,
            "lines": self.lines,
        }
```

Core logic (`src/lib/text_metrics/analyze.py`):

```python
"""Deterministic word and line analysis for UTF-8 files."""

from __future__ import annotations

from pathlib import Path

from lib.text_metrics.models import InvalidTextFileError, WordStats


def analyze_file(path: Path, *, encoding: str = "utf-8") -> WordStats:
    """Read *path* and compute deterministic word and line counts."""
    if not path.is_file():
        raise InvalidTextFileError(f"Not a regular file: {path}")
    try:
        text = path.read_text(encoding=encoding)
    except (OSError, UnicodeDecodeError) as exc:
        raise InvalidTextFileError(f"Cannot read {path}: {exc}") from exc

    return WordStats(
        path=str(path.resolve()),
        words=len(text.split()),
        lines=len(text.splitlines()),
    )
```

Public capability facade (`src/lib/text_metrics/__init__.py`):

```python
"""Public surface for the shared text_metrics capability."""

from __future__ import annotations

from lib.text_metrics.analyze import analyze_file
from lib.text_metrics.models import InvalidTextFileError, WordStats

__all__ = ["InvalidTextFileError", "WordStats", "analyze_file"]
```

Thin Click adapter (`src/cli/word_stats.py`):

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

from lib.text_metrics import InvalidTextFileError, analyze_file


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


if __name__ == "__main__":
    main()
```
