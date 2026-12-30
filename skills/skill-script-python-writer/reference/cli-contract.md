# CLI Contract

Workspace Click adapter rules and `cli.runtime` contract for `scripts/python/`. For
general `clig.dev` ergonomics (`NO_COLOR`, `TERM=dumb`, TTY detection, help design),
consult `python-architecture-guide -> reference/cli-architecture.md`.

## Thin Click Adapter Rules

Keep one small file per CLI under `src/cli/<snake_name>.py` (target <= 80–120 lines):

- **Use `src/cli/runtime.py` exclusively for shared transport:** Import
  `CONTEXT_SETTINGS` (`-h`/`--help`), `ExitCode`, `OutputFormat`, `format_json`,
  and `emit_error_and_exit` (which wraps `format_error`) instead of duplicating literals
  or formatting.
- **Typed paths and choices:** Pass `path_type=Path` to new `click.Path(...)` options
  (unless raw `str` validation is needed for custom `ExitCode.USAGE` diagnostics), and
  build format choices from `OutputFormat` rather than bare string literals.
- **Testable stdin:** Read stdin via `click.get_text_stream("stdin").read()` so
  `CliRunner.invoke(main, ..., input="...")` behaves deterministically.
- **Explicit error mapping:** Let `SystemExit` and `click.ClickException` propagate.
  Map expected domain or I/O exceptions via `emit_error_and_exit(exc, code, cause=exc)`.
  For new or refactored interruptible CLIs, catch `KeyboardInterrupt` at the CLI
  boundary to exit `ExitCode.INTERRUPTED` (`130`), and cover that branch with a unit
  test raising `KeyboardInterrupt` to preserve 100% unit branch coverage.
- **Facade imports only:** Import from `lib.<capability>`, never private submodules.

## Stdout Purity And Exit Codes

- **Stdout:** Emit only machine-readable payloads (canonical JSON, resolved paths, or
  explicit line/NUL-delimited streams).
- **Stderr:** Emit `Error: <detail>` lines (via `emit_error_and_exit`, which wraps
  `format_error`), warnings, and opt-in `--verbose` progress with
  `click.echo(..., err=True)`.
- **Exit codes (`ExitCode`):** `0` (`SUCCESS`), `1` (`FAILURE` — validation/domain
  failure), `2` (`USAGE` — flag conflict, malformed input, or blocked input), `3`
  (`ENVIRONMENT` — missing schema or OS write error), `130` (`INTERRUPTED` — `SIGINT`
  / `KeyboardInterrupt`).

## Unit-Testable Adapter Seam

Marker classification controls inclusion in the 100% `unit` gate. Fast in-process
`CliRunner.invoke(...)` tests marked `@pytest.mark.unit` test adapter transport and
error branches and count toward the unit branch gate; end-to-end fixture or filesystem
CLI runs carry `@pytest.mark.integration`. Keep parsing and domain logic inside
`src/lib/`, using in-process `CliRunner.invoke(...)` or `main.callback(...)` to cover
every adapter branch in `@pytest.mark.unit` tests. Keep `if __name__ == "__main__":` as
the sole bottom guard (excluded by `exclude_also`).

## Idiomatic `cli.runtime` Adapter Example

```python
"""CLI adapter for word-stats deterministic text metrics."""

from __future__ import annotations

from pathlib import Path

import click

from cli.runtime import (
    CONTEXT_SETTINGS,
    ExitCode,
    OutputFormat,
    emit_error_and_exit,
    format_json,
)
from lib.text_metrics import InvalidTextFileError, analyze_file


@click.command(name="word-stats", context_settings=CONTEXT_SETTINGS)
@click.argument(
    "input_path",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
@click.option(
    "--format",
    "output_format",
    type=click.Choice([OutputFormat.JSON.value, OutputFormat.TEXT.value]),
    default=OutputFormat.JSON.value,
    show_default=True,
    help="Output format written to stdout.",
)
def main(input_path: Path, output_format: str) -> None:
    """Compute word and line counts for INPUT_PATH."""
    try:
        stats = analyze_file(input_path)
    except KeyboardInterrupt as exc:
        emit_error_and_exit("interrupted", ExitCode.INTERRUPTED, cause=exc)
    except InvalidTextFileError as exc:
        emit_error_and_exit(exc, ExitCode.FAILURE, cause=exc)

    if output_format == OutputFormat.JSON:
        click.echo(format_json(stats.to_dict(), sort_keys=True))
    else:
        click.echo(f"words={stats.words} lines={stats.lines}")


if __name__ == "__main__":
    main()
```
