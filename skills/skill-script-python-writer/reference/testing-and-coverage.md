# Testing And Coverage

Pytest classification, Click 8.2+ `CliRunner` semantics, enforced 100% unit test
coverage, and clean exclusion rules for `scripts/python/`.

For general Python test collection and coverage-denominator mechanics, load
`python-project-reference` and consult
`python-project-reference -> reference/test-evidence-and-coverage.md`.

## `tests/conftest.py` Enforcement And Test Organization

`scripts/python/tests/conftest.py` enforces two workspace-wide contracts:

- **Mandatory single classification hook:** `pytest_collection_modifyitems` inspects
  every collected test and raises `pytest.UsageError` if any test lacks
  `@pytest.mark.unit` / `@pytest.mark.integration` or carries both.
- **Automatic `src/` path injection and fixtures:** `conftest.py` prepends `src/` to
  `sys.path` and provides shared fixtures (`runner`, `sample_text`, `empty_file`).

Mirror the capability structure in `tests/` so test files stay small and focused
(`tests/test_<capability>_<module>.py` for unit suites; `tests/test_<cli>_cli.py` for
CLI integration suites). Set a module-level marker once when every test in a file shares
the same class:

```python
import pytest

pytestmark = pytest.mark.unit
```

### Unit Vs. Integration Boundary

- **`unit`:** Calls capability functions (`lib.<capability>`) and thin CLI callbacks
  (`cli.<mod>.main.callback`) directly using `tmp_path` and targeted `monkeypatch`
  overrides. Never invokes `CliRunner`, console entry points, or external subprocesses.
- **`integration`:** Exercises `CliRunner.invoke(...)`, registered console entry points,
  subprocesses, or multi-step workflows. Runs in the full suite (`pytest -q`) and never
  counts toward the 100% unit-only coverage gate.

## Pytest And Click 8.2+ Gotchas

- **Click 8.2+ / 8.4 `CliRunner` stderr separation:** Click 8.2 removed
  `mix_stderr=False`. `CliRunner()` separates streams by default: assert on
  `result.stdout` for stdout purity, `result.stderr` for `Error:` diagnostics, and
  `result.output` only when combined output is intentional.
- **Patch where looked up, not where defined:** With `monkeypatch.setattr(...)`, target
  the importing module (e.g., `monkeypatch.setattr(cli_mod, "analyze_file", fake)`), not
  the defining module, or the imported reference stays unpatched.
- **Prefer `tmp_path` over `isolated_filesystem()`** for unit tests and explicit-path CLI
  tests; reserve `runner.isolated_filesystem()` for testing relative-path CLI behavior.
- **Anti-gaming assertion discipline:** Cover empty inputs, Unicode, missing/directory
  paths, malformed YAML/JSON, symlink/root escapes, permission/decode errors, and every
  non-zero exit code. Assert observable return values, raised exceptions, stderr content,
  and disk state — never write assertion-free calls or mock away the entire module under
  test merely to satisfy 100% line coverage.

## Verified Marked Test Examples

Unit tests (`tests/test_text_metrics_analyze.py`):

```python
"""Unit tests for text_metrics capability and word-stats CLI callback."""

from __future__ import annotations

from pathlib import Path

import pytest

from cli.word_stats import main
from lib.text_metrics import InvalidTextFileError, analyze_file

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
    """Exercise thin CLI adapter error mapping directly as a unit test."""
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

CLI integration tests (`tests/test_word_stats_cli.py`):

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

## Enforced 100% Unit Coverage Gate And Exclusion Policy

Always run pytest via `uv run --directory scripts/python` (running `--project` from the
repo root collects broken tests under `archive/`):

- **Focused edit loop (skip repo-wide floor):**
  `uv run --directory scripts/python pytest --no-cov tests/test_<name>.py`
- **Mandatory 100% unit-only gate (fixed denominator across all of `cli` and `lib`):**
  ```sh
  COVERAGE_FILE=.coverage.unit uv run --directory scripts/python pytest \
    -c pyproject.toml -o addopts= tests -m unit \
    --cov=cli --cov=lib --cov-config=pyproject.toml \
    --cov-report=term-missing --cov-fail-under=100
  ```
- **Full-suite gate (unit + integration together):**
  `uv run --directory scripts/python pytest -q`

Keep `.coverage.unit` and `.coverage.full` separate; never pass `--cov-append` or use
full-suite coverage to substitute for the 100% unit gate.

### Clean Coverage Exclusion Policy

Global exclusions in `pyproject.toml` are strictly limited to unexecutable structural
forms (`if __name__ == "__main__":`, `if TYPE_CHECKING:`, `@overload`, and protocol/stub
`...` bodies). Never add `# pragma: no cover` to skip reachable error handling, CLI
branches, or modules; use a line-local `# pragma: no cover` only with an inline rationale
for genuinely unreachable defensive guards.
