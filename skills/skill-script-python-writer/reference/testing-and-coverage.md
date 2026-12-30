# Testing And Coverage

Workspace pytest enforcement and 100% unit branch coverage gate for `scripts/python/`.
For general pytest architecture, verified fakes, and coverage mechanics, consult
`python-testing-guide -> reference/test-architecture-and-layers.md`,
`python-testing-guide -> reference/coverage-and-ci-verification.md`, and
`python-style-guide -> reference/testing-best-practices.md`.

## Layered Suite And `conftest.py` Enforcement

`scripts/python/tests/conftest.py` enforces two workspace-specific rules, while
`scripts/python/pyproject.toml` configures `--import-mode=importlib` so suites run
against the uv-installed package under `src/` without `sys.path` mutation:

- **Single classification marker:** `pytest_collection_modifyitems` raises
  `pytest.UsageError` unless every test carries exactly one of `@pytest.mark.unit`,
  `@pytest.mark.integration`, or `@pytest.mark.contract`. Set `pytestmark` once per
  module inside `tests/{unit,contract,integration}/`.
- **Helper assert rewriting:** `pytest.register_assert_rewrite("tests.helpers")` is
  registered at module top for full diffs in shared builders.

## Click 8.2+ And Anti-Over-Mocking Rules

- **Separated streams:** Click 8.2+ `CliRunner()` separates `result.stdout` and
  `result.stderr` by default (omit removed `mix_stderr=False`). Assert machine output on
  `result.stdout` and diagnostics on `result.stderr`.
- **Avoid unowned-internal mocks in new and refactored tests:** Use `tmp_path`, injected
  `Protocol` fakes from `tests/fakes/`, and `CliRunner(input=...)` instead of patching
  `pathlib.Path.*`, `os.*`, or `click.get_text_stream`. Pass an explicit stream seam
  when new or refactored tests need failing stdin behavior.
- **Observable assertions:** Exercise empty files, non-UTF-8 bytes, symlink escapes,
  malformed YAML/JSON, and every non-zero `ExitCode` with value, attribute, and disk
  assertions rather than assertion-free calls.

## 100% Unit Branch Coverage Gate

Always invoke pytest via `uv run --directory scripts/python` so pytest reads
`scripts/python/pyproject.toml` and ignores unrelated repo paths:

- **Focused edit loop:**
  `uv run --directory scripts/python pytest --no-cov tests/unit/<capability>/test_<mod>.py`
- **Unit branch coverage gate (matches root `Makefile`):**
  ```sh
  COVERAGE_FILE=.coverage.unit uv run --directory scripts/python pytest \
    -c pyproject.toml -o addopts= --import-mode=importlib tests -m unit \
    --cov=cli --cov=lib --cov-config=pyproject.toml \
    --cov-report=term-missing --cov-fail-under=100 -q
  ```
- **Full suite:** `uv run --directory scripts/python pytest -q`

Keep `.coverage.unit` separate from `.coverage.full` by omitting `--cov-append`. Use
`exclude_also` (rather than `exclude_lines`) in `[tool.coverage.report]` strictly for
unexecutable structural forms, and cover every reachable handler directly instead of
adding `# pragma: no cover`.
