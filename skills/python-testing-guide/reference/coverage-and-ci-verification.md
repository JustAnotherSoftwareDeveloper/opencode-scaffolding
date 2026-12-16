# Coverage And CI Verification

Measure test execution honestly using branch coverage, understand `coverage.py` core and
denominator mechanics, capture output/logs cleanly, and prevent false confidence from
gaming metrics.

## Enterprise `coverage.py` Configuration (`pyproject.toml`)

Always measure **branch coverage** (`branch = true`) rather than line-only coverage — line
coverage reports 100% on an `if cond:` statement even when the implicit `else` branch was
never tested:

```toml
[tool.coverage.run]
branch = true
source = ["src"]
parallel = true
# On Python 3.12+, sys.monitoring ('sysmon') dramatically cuts tracing overhead
# (falls back or use 'ctrace' if dynamic test contexts are required)
core = "sysmon"
omit = [
    "*/__main__.py",
    "*/migrations/*",
]

[tool.coverage.report]
show_missing = true
skip_covered = false
precision = 1
fail_under = 85
exclude_also = [
    "if TYPE_CHECKING:",
    "class .*\\bProtocol\\):",
    "@(abc\\.)?abstractmethod",
    "def __repr__",
    "raise NotImplementedError",
    "assert_never\\(",
    "if __name__ == .__main__.:",
]
```

## Non-Obvious `coverage.py` Mechanics

- **`source` vs. `include`:** Prefer `source = ["src"]` (or package names) so `coverage.py`
  discovers and reports **unimported files** as 0% covered. Using `include` without
  `source` only filters files that happened to be imported, silently inflating your
  percentage by hiding untouched modules.
- **Parallel mode & `coverage combine`:** When running across `pytest-xdist` workers,
  subprocesses, or CI matrix jobs, set `parallel = true` so each process writes a unique
  `.coverage.<host>.<pid>.<rand>` file instead of clobbering `.coverage`, then merge with
  `coverage combine` before reporting (`pytest-cov` handles xdist combining automatically).
- **`sysmon` vs. `ctrace` parity and non-comparability:** Coverage numbers are only
  comparable when measured with the same mode (line vs. branch), execution core (`sysmon`
  vs. `ctrace`), measured `source` universe, and exclusions. Moving or deleting an
  untested file moves the percentage without any behavioral change (denominator drift).
- **Import-time lines:** If coverage starts *after* a module is already imported (for
  example, via a `conftest.py` import before `pytest-cov` initializes), top-level `def` and
  `class` lines appear missed even though their bodies executed.
- **Arc coverage ≠ condition/MC-DC coverage:** Branch coverage tracks control-flow arcs,
  not every boolean sub-expression inside `if a and b or c:`. Test compound conditions
  explicitly.
- **No coverage gaming:** Use `exclude_also` regexes cleanly for typing/protocol/abstract
  stubs and reserve inline `# pragma: no cover` for genuinely unreachable defensive paths.
  Never write assertion-free tests solely to hit a percentage floor.

## Brownfield Ratcheting (`diff-cover`)

When inheriting a legacy codebase with low global coverage, do not lower `fail_under` to
meaningless numbers or block every PR on untouched legacy code. Run **`diff-cover`** in
CI on the XML report (`pytest --cov=src --cov-branch --cov-report=xml`) to enforce high
branch coverage (e.g., `--fail-under=90`) on **every newly added or modified line** in the
PR while incrementally raising the repository floor.

## Output Capture And Helper Assertion Rewriting

- **`capsys` vs. `capfd`:** `capsys` captures Python-level `sys.stdout`/`sys.stderr` writes
  only. When testing C extensions or child `subprocess` output, use **`capfd`** (file
  descriptor level) or `subprocess.run(..., capture_output=True, text=True)`.
- **`caplog`:** Captures stdlib `logging` records propagated to the root logger (check
  `caplog.at_level(logging.INFO)`). Remember loggers with `propagate=False` or non-stdlib
  `structlog.PrintLoggerFactory()` bypass `caplog` (use `structlog.testing.capture_logs()`).
- **Rich diffs in shared test helpers (`register_assert_rewrite`):** Pytest rewrites
  `assert` statements automatically in `test_*.py` files for rich failure diffs, **not** in
  helper modules under `tests/helpers/`. Call `pytest.register_assert_rewrite("tests.helpers")`
  at the top of root `tests/conftest.py` (before importing helpers) so helper assertions
  produce full diagnostic diffs.
