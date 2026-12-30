# Testing And Coverage

Workspace pytest classification, layered suite layout, Click 8.2+ `CliRunner` stream
separation, and the enforced 100% unit branch coverage gate for `scripts/python/`.

For general pytest architecture, verified fakes, `conftest.py` hygiene, and coverage
denominator mechanics, consult `python-testing-guide -> reference/test-architecture-and-layers.md`,
`python-testing-guide -> reference/coverage-and-ci-verification.md`, and
`python-style-guide -> reference/testing-best-practices.md`.

## Layered Test Organization And `conftest.py` Enforcement

`scripts/python/tests/` mirrors `python-testing-guide` with strict classification enforced
in `tests/conftest.py`:

- **Mandatory single marker hook:** `pytest_collection_modifyitems` raises
  `pytest.UsageError` if any collected test lacks one of `@pytest.mark.unit`,
  `@pytest.mark.integration`, or `@pytest.mark.contract`, or carries more than one.
- **No `sys.path` hacks:** Tests run with `--import-mode=importlib` against the
  uv-installed package under `src/`; do not mutate `sys.path` in `conftest.py`.
- **Helper assertion rewriting:** Register `pytest.register_assert_rewrite("tests.helpers")`
  at the top of `tests/conftest.py` so shared helper assertions produce full pytest diffs.

Place tests in the matching layer directory and set `pytestmark` once per module:

- `tests/unit/<capability>/test_<module>.py` (`pytestmark = pytest.mark.unit`) — fast
  hermetic unit tests covering capability modules and direct `cli.<mod>.main.callback`
  branch/error mapping using `tmp_path` and verified fakes from `tests/fakes/`.
- `tests/contract/test_<subject>.py` (`pytestmark = pytest.mark.contract`) — schema
  parity, AST import-boundary guards, and fake-vs-real protocol contract suites.
- `tests/integration/test_<cli>_cli.py` (`pytestmark = pytest.mark.integration`) —
  Click `CliRunner.invoke(...)`, registered console script entry points, and multi-step
  filesystem workflows.

## Click 8.2+ / 8.4 And Anti-Over-Mocking Rules

- **Separate stdout and stderr assertions:** Click 8.2+ `CliRunner()` separates streams
  by default (do not pass removed `mix_stderr=False`). Assert on `result.stdout` for
  machine-output purity and `result.stderr` for `Error:` or `--verbose` diagnostics.
- **Do not mock what you don't own:** Never patch `pathlib.Path.*`, `os.*`, or
  `click.get_text_stream` to simulate filesystem or stream behavior when `tmp_path`,
  injected `Protocol` fakes (`FakeClock`, fake collectors), or real `CliRunner(input=...)`
  test the real contract cleanly. When a double on an owned boundary is unavoidable, use
  `create_autospec(..., instance=True)`.
- **Anti-gaming discipline:** Cover empty inputs, Unicode/non-UTF-8 bytes, missing or
  directory paths, malformed YAML/JSON, symlink/root escapes, and every non-zero exit
  code. Assert observable return values, structured exception attributes, stderr text,
  and disk state — never write assertion-free calls to satisfy coverage.

## Enforced 100% Unit Branch Coverage Gate

Always invoke pytest via `uv run --directory scripts/python` so pytest reads
`scripts/python/pyproject.toml` and ignores unrelated directories outside
`scripts/python/`:

- **Focused edit loop (skip repo-wide floor):**
  `uv run --directory scripts/python pytest --no-cov tests/unit/<capability>/test_<mod>.py`
- **Mandatory 100% unit branch coverage gate (fixed denominator across `cli` and `lib`):**
  ```sh
  COVERAGE_FILE=.coverage.unit uv run --directory scripts/python pytest \
    -c pyproject.toml -o addopts= tests -m unit \
    --cov=cli --cov=lib --cov-config=pyproject.toml \
    --cov-report=term-missing --cov-fail-under=100
  ```
- **Full-suite gate (unit + contract + integration together):**
  `uv run --directory scripts/python pytest -q`

Keep `.coverage.unit` and `.coverage.full` separate; never pass `--cov-append` or use
full-suite coverage to substitute for the 100% unit branch gate.

### Clean `exclude_also` Policy

Use `exclude_also` (never `exclude_lines`, which silently strips `# pragma: no cover`) in
`[tool.coverage.report]`, restricted to unexecutable structural forms (`if __name__ ==
"__main__":`, `if TYPE_CHECKING:`, `class .*\bProtocol\):`, `@overload`, `assert_never\(`,
`raise NotImplementedError`, and stub `...` bodies). Never add `# pragma: no cover` to
skip reachable error handlers, CLI branches, or modules; allow line-local pragmas only
with an inline rationale for genuinely unreachable defensive guards.
