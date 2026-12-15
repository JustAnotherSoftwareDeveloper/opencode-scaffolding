# Testing And Coverage

Pytest classification, Click 8.2+ `CliRunner` semantics, dual coverage gates, and
exclusion rules enforced in `scripts/python/`.

## `tests/conftest.py` Enforcement And Fixtures

`scripts/python/tests/conftest.py` enforces two workspace-wide contracts:

- **Single classification hook:** `pytest_collection_modifyitems` inspects every
  collected test and raises `pytest.UsageError` if any test lacks `@pytest.mark.unit` /
  `@pytest.mark.integration` or carries both.
- **Automatic `src/` path injection and fixtures:** `conftest.py` prepends `src/` to
  `sys.path` and provides `runner` (`CliRunner`), `sample_text` (`Path`), and
  `empty_file` (`Path`).

When every test in a file belongs to the same class, set a module-level marker once
instead of repeating decorators:

```python
import pytest

pytestmark = pytest.mark.unit
```

### Unit Vs. Integration Boundary

- **`unit`:** Calls production functions directly (`lib.*` or `cli.<mod>.main.callback`)
  with isolated filesystem (`tmp_path`) or targeted `monkeypatch` overrides. Does not
  invoke Click's CLI layer, console entry points, or subprocesses.
- **`integration`:** Exercises `CliRunner.invoke(...)`, console entry points,
  subprocesses, or multi-module workflows. Integration tests run in the full suite but
  never count toward the 100% unit-only coverage gate.

## Testing Idioms And Click 8.2+ Gotchas

- **Click 8.2+ / 8.4 `CliRunner` stderr separation:** Click 8.2 removed the
  `mix_stderr=False` constructor argument. `CliRunner()` now separates streams by
  default: inspect `result.stdout` for stdout purity, `result.stderr` for `Error:`
  diagnostics, and `result.output` only when combined output is intended.
- **Patch where looked up, not where defined:** With `monkeypatch.setattr(...)`, target
  the importing module (e.g., `monkeypatch.setattr(cli_mod, "analyze_file", fake)`),
  not the originating `lib` module, or the imported binding stays unpatched.
- **Prefer `tmp_path` over `isolated_filesystem()`** for unit tests and whenever passing
  explicit file paths; reserve `runner.isolated_filesystem()` for testing relative-path
  CLI behavior.
- **Test real failure contracts:** Cover empty files, Unicode content, missing or
  directory paths, malformed JSON/YAML, symlink/root escapes, permission/decode errors,
  and every non-zero exit code. Assert observable return values, stderr content, and
  disk side effects — never write assertion-free calls merely to tick line coverage.

## Verified Marked Test Examples

Unit test (`tests/test_word_stats.py`):

```python
"""Unit tests for word-stats core logic and CLI callback."""

from __future__ import annotations

from pathlib import Path

import pytest

from cli.word_stats import main
from lib.word_stats.core import InvalidTextFileError, analyze_file

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("content", "expected_words", "expected_lines"),
    [
        ("", 0, 0),
        ("   \n\t ", 0, 2),
        ("alpha beta\ngamma\n", 3, 2),
    ],
)
def test_analyze_file_counts(
    tmp_path: Path,
    content: str,
    expected_words: int,
    expected_lines: int,
) -> None:
    """Count words and lines deterministically across edge inputs."""
    target = tmp_path / "sample.txt"
    target.write_text(content, encoding="utf-8")

    result = analyze_file(target)

    assert result.words == expected_words
    assert result.lines == expected_lines


def test_analyze_file_rejects_directory(tmp_path: Path) -> None:
    """Reject directories with InvalidTextFileError."""
    with pytest.raises(InvalidTextFileError, match="Not a regular file"):
        analyze_file(tmp_path)


def test_cli_callback_maps_error_to_exit_1(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Exercise CLI error handling directly as a unit test."""
    assert main.callback is not None
    with pytest.raises(SystemExit) as exc_info:
        main.callback(
            input_path=tmp_path,
            output_format="json",
            verbose=True,
        )

    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "Inspecting:" in captured.err
    assert "Error: Not a regular file" in captured.err
```

CLI integration test (`tests/test_word_stats_cli.py`):

```python
"""CLI integration tests for word-stats."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from cli.word_stats import main

pytestmark = pytest.mark.integration


def test_cli_emits_pure_json_stdout(
    runner: CliRunner,
    tmp_path: Path,
) -> None:
    """Keep stdout valid JSON even when --verbose logs to stderr."""
    target = tmp_path / "input.txt"
    target.write_text("one two\nthree\n", encoding="utf-8")

    result = runner.invoke(main, [str(target), "--verbose"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["words"] == 3
    assert payload["lines"] == 2
    assert "Inspecting:" in result.stderr


def test_cli_rejects_missing_file_with_exit_2(runner: CliRunner) -> None:
    """Click rejects nonexistent paths with exit code 2."""
    result = runner.invoke(main, ["/nonexistent/path.txt"])

    assert result.exit_code == 2
    assert result.stdout == ""
    assert "does not exist" in result.stderr
```

## Dual Coverage Gates And Exclusion Policy

Always run pytest via `uv run --directory scripts/python` (running `--project` from the
repo root collects broken tests under `archive/`):

- **Focused edit loop (skip repo-wide 85% floor):**
  `uv run --directory scripts/python pytest --no-cov tests/test_<name>.py`
- **Strict 100% unit-only gate (fixed denominator across all of `cli` and `lib`):**
  ```sh
  COVERAGE_FILE=.coverage.unit uv run --directory scripts/python pytest \
    -c pyproject.toml -o addopts= tests -m unit \
    --cov=cli --cov=lib --cov-config=pyproject.toml \
    --cov-report=term-missing --cov-fail-under=100
  ```
- **Full-suite compatibility gate (`.coverage.full`, `fail_under = 85`):**
  `uv run --directory scripts/python pytest -q`

Keep `.coverage.unit` and `.coverage.full` separate; never pass `--cov-append` or use
full-suite coverage to substitute for the 100% unit gate.

### Coverage Exclusion Policy

`scripts/python/tests/test_coverage_exclusion_policy.py` enforces that `TYPE_CHECKING`
blocks and ellipsis (`...`) statements stay measurable (not silently excluded). Only
`if __name__ == "__main__":` is globally excluded in `pyproject.toml`. Use line-local
`# pragma: no cover` only with an inline rationale for genuinely unreachable defensive
branches or out-of-runtime fallbacks — never to skip untested error handling, CLI
branches, or modules.
