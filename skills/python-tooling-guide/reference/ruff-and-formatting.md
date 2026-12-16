# Ruff And Formatting

Ruff replaces Flake8, Black, isort, pyupgrade, bandit-lint, and dozens of plugins in one
Rust binary. Configure it explicitly so it catches genuine bugs and security flaws without
fighting its own formatter or breaking Pydantic/FastAPI runtime annotations.

## Recommended Enterprise `pyproject.toml` Ruleset

```toml
[tool.ruff]
target-version = "py312"
line-length = 88

[tool.ruff.lint]
select = [
    "E",     # pycodestyle errors
    "W",     # pycodestyle warnings
    "F",     # Pyflakes (unused imports, undefined names, logic bugs)
    "I",     # isort (deterministic import grouping & sorting)
    "UP",    # pyupgrade (modernize syntax for target-version)
    "B",     # flake8-bugbear (mutable defaults, B012 finally return, real bugs)
    "S",     # flake8-bandit (SAST: shell=True, pickle, weak crypto, hardcoded secrets)
    "ASYNC", # flake8-async (blocking calls inside async def, Trio/asyncio traps)
    "DTZ",   # flake8-datetimez (forbid naive datetime calls)
    "TRY",   # tryceratops (exception-handling discipline, raise ... from)
    "PT",    # flake8-pytest-style (pytest fixture, raises, parametrize hygiene)
    "SIM",   # flake8-simplify (clearer boolean/context-manager constructs)
    "TC",    # flake8-type-checking (TYPE_CHECKING import hygiene)
    "ERA",   # eradicate (forbid commented-out dead code)
    "PERF",  # perflint (prevent quadratic/wasteful loop idioms)
    "PLC",   # Pylint convention
    "PLE",   # Pylint error
    "PLW",   # Pylint warning
    "RUF",   # Ruff-native bug & noqa hygiene (RUF100 flags unused noqa!)
]
ignore = [
    # Mandatory formatter-conflict ignores per official Astral Ruff docs:
    "COM812",  # missing-trailing-comma conflicts with ruff format
    "ISC001",  # single-line implicit string concat conflicts with ruff format
    # Pragmatic enterprise overrides (adjust per repo):
    "TRY003",  # allow clear inline exception messages
]

[tool.ruff.lint.flake8-type-checking]
strict = true
# Critical: prevent TC rules from moving runtime-evaluated annotations into TYPE_CHECKING
runtime-evaluated-base-classes = [
    "pydantic.BaseModel",
    "pydantic_settings.BaseSettings",
    "sqlalchemy.orm.DeclarativeBase",
]

[tool.ruff.lint.per-file-ignores]
"tests/**/*" = [
    "S101",    # assert is required in pytest
    "S105",    # allow obvious test fixture credential strings
    "S106",
    "PLR2004", # allow inline test constants
]
```

## Critical Official Ruff Traps

- **Formatter vs. Linter Conflicts:** Never enable `COM812`, `ISC001`, `W191`, `E111`,
  `E114`, `E117`, `D206`, `D300`, or `Q000`–`Q003` alongside `ruff format`. Always run
  `ruff check --fix` **before** `ruff format` when auto-fixing, and in CI run both
  `uv run ruff format --check .` and `uv run ruff check .` (formatting is **not** linting —
  `ruff format` does not sort imports (`I`) or run bug/security rules!).
- **`E501` and `ruff format`:** The formatter wraps code to `line-length` best-effort, but
  cannot wrap long URLs, string literals, or comments. Either ignore `E501` when relying on
  `ruff format` or explicitly keep `E501` active where strict line limits are required.
- **`flake8-type-checking` (`TC`) with Pydantic / FastAPI / SQLAlchemy:** Without
  `runtime-evaluated-base-classes` (or `runtime-evaluated-decorators`), Ruff's `TC001`–`TC003`
  auto-fixes move model field types inside `if TYPE_CHECKING:`, crashing Pydantic/FastAPI
  schema building at runtime.
- **Never select `ALL` blindly:** Enabling `select = ["ALL"]` silently activates
  contradictory rules (`D203` vs. `D211`, `D212` vs. `D213`) and pulls in unstable rules on
  every Ruff upgrade. Select rule families explicitly.

## Configuration Discovery, Probes, And Fix Safety

- **Config precedence:** `.ruff.toml` > `ruff.toml` > `pyproject.toml` (only if
  `[tool.ruff]` is present). Discovery is hierarchical per directory and does **not** merge
  parent configs unless `extend = "../pyproject.toml"` is explicitly set.
- **`--config` trap:** Passing `ruff check --config path/to/ruff.toml` disables automatic
  `requires-python` inference from `pyproject.toml` and resolves relative `exclude` paths
  against the working directory rather than the config file's directory.
- **Direct-path override:** Passing an explicit file path (`ruff check src/generated.py`)
  bypasses `exclude` unless `force-exclude = true` is set in config.
- **Built-in inspection probes (never guess effective config):**
  - `uv run ruff check --show-settings` — prints the exact resolved config file,
    `target-version`, selected/ignored rules, and `per-file-ignores`.
  - `uv run ruff check --show-files` — prints the exact file list Ruff will analyze (catch
    empty or misconfigured target sets immediately).
  - `uv run ruff rule B012` — prints full documentation and examples for any rule code.
- **Safe vs. unsafe fixes:** `ruff check --fix` applies only **safe** fixes (preserving
  semantics). Never pass `--unsafe-fixes` blindly in automation; review every unsafe fix
  diff manually.
- **Suppressing rare false positives:** Always target a specific rule code with a brief
  reason (`# noqa: S603 - hardcoded trusted binary path`), never bare `# noqa`. Keep
  `RUF100` enabled so stale `# noqa` comments are automatically flagged and removed.
- **Brownfield ratcheting:** When adopting Ruff in a legacy repo, commit baseline formatting
  in one isolated commit (and add its SHA to `.git-blame-ignore-revs`), then tighten rule
  families incrementally or gate PRs with `ruff check --diff` / per-file-ignores while
  draining legacy debt.
