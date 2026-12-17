# Ruff And Formatting

Ruff replaces Flake8, Black, isort, pyupgrade, bandit-lint, and dozens of plugins in one
Rust binary. Configure it explicitly so it catches genuine bugs and security flaws without
fighting its own formatter or breaking Pydantic/FastAPI runtime annotations.

## `ruff.toml` vs. `pyproject.toml`

The house convention for greenfield projects is a standalone `ruff.toml`: it keeps
linter configuration separate from packaging and project metadata, composes cleanly with
`extend`, and keeps a large `pyproject.toml` free of `[tool.ruff]` noise. This is an
explicit house convention, not an Astral recommendation. `ruff.toml`, `.ruff.toml`, and
`pyproject.toml` implement the same schema with equivalent semantics, and Astral's docs
express no preference between them. SciPy's standalone `tools/linting/lint.toml` is
real-world precedent for the split, not an official recommendation. In brownfield
repositories that already configure Ruff inside `pyproject.toml`, preserve the existing
location unless migrating the config is explicitly in scope.

Config precedence, discovery, and the `--config` traps live once in "Configuration
Discovery, Probes, And Fix Safety" below: `.ruff.toml` > `ruff.toml` > `pyproject.toml`,
nearest file wins, and parent configs are never merged without `extend`. `extend` rule
merging is asymmetric: a child `lint.select` establishes a new baseline and discards
parent `lint.ignore` entries, while omitting `lint.select` inherits the parent selection
and accumulates ignores.

## Recommended Enterprise `ruff.toml` Ruleset

```toml
# ruff.toml
target-version = "py312"
line-length = 88

[lint]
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
    "D",     # pydocstyle (enforce Google-style docstring conventions)
]
# Google convention disables D400, D401, and D404; the house summary rules re-enable
# exactly these three with fully qualified codes (broad prefixes are not allowed here).
extend-select = ["D400", "D401", "D404"]
ignore = [
    # Formatter-conflict rules: `ruff format` emits a warning when an incompatible rule
    # is enabled and does not disable it automatically, so list them explicitly.
    # D203 is already excluded by the Google pydocstyle convention.
    "W191",    # tab-indentation conflicts with ruff format
    "E111",    # indentation not a multiple of four conflicts with ruff format
    "E114",    # indentation not a multiple of four (comment) conflicts
    "E117",    # over-indented conflicts with ruff format
    "D206",    # docstring indentation conflicts with ruff format
    "D300",    # triple double quotes conflict with ruff format
    "COM812",  # missing-trailing-comma conflicts with ruff format
    "ISC001",  # single-line implicit string concat conflicts with ruff format
    "ISC002",  # multi-line implicit string concat has a conditional formatter conflict
    # Pragmatic enterprise overrides (adjust per repo):
    "TRY003",  # allow clear inline exception messages
]

[lint.pydocstyle]
convention = "google"

[lint.flake8-type-checking]
strict = true
# Critical: prevent TC rules from moving runtime-evaluated annotations into TYPE_CHECKING
runtime-evaluated-base-classes = [
    "pydantic.BaseModel",
    "pydantic_settings.BaseSettings",
    "sqlalchemy.orm.DeclarativeBase",
]

[lint.per-file-ignores]
"tests/**/*" = [
    "S101",    # assert is required in pytest
    "S105",    # allow obvious test fixture credential strings
    "S106",
    "PLR2004", # allow inline test constants
    "D",       # tests don't need full docstrings on every helper
]
```

The equivalent `pyproject.toml` form wraps every section under `[tool.ruff]` (e.g.,
`[tool.ruff.lint]`, `[tool.ruff.lint.pydocstyle]`). Both are valid — choose one
and use it consistently.

## Critical Official Ruff Traps

- **Formatter vs. Linter Conflicts:** `ruff format` does not disable conflicting lint
  rules. It emits a warning when an incompatible rule or setting is enabled, and the
  documented remedy is to disable those rules in `lint.ignore` — the `ignore` list in the
  ruleset above covers exactly this for the selected families (`D203` is already excluded
  by the Google convention; other documented formatter conflicts are `Q000`–`Q004` and
  `COM819`).
  Always run `ruff check --fix` **before** `ruff format` when auto-fixing, and in CI run
  both `uv run ruff format --check .` and `uv run ruff check .` (formatting is **not**
  linting — `ruff format` does not sort imports (`I`) or run bug/security rules!).
- **`E501` and `ruff format`:** The formatter wraps code to `line-length` best-effort, but
  cannot wrap long URLs, string literals, or comments. `E501` can remain active alongside
  the formatter even though formatted code may exceed the limit; alternatively ignore
  `E501` when relying on `ruff format`.
- **`flake8-type-checking` (`TC`) with Pydantic / FastAPI / SQLAlchemy:** Without
  `runtime-evaluated-base-classes` (or `runtime-evaluated-decorators`), Ruff's `TC001`–`TC003`
  auto-fixes move model field types inside `if TYPE_CHECKING:`, crashing Pydantic/FastAPI
  schema building at runtime.
- **Never select `ALL` blindly:** `select = ["ALL"]` automatically disables conflicting
  pydocstyle rules such as `D203`/`D211` and `D212`/`D213`, but explicit `select` is still
  recommended because every Ruff upgrade implicitly activates new rules. `"D"` with
  `convention = "google"` resolves the same conflict pairs by excluding `D203` and `D213`.
- **`pydocstyle` (`D`) rule selection:** `D` rules are not enabled by default, so
  `select = ["D"]` is required even when a convention is set. `convention = "google"` then
  disables every rule not included in the convention. The Google convention includes all
  `D` rules except `D203`, `D204`, `D213`, `D215`, `D400`, `D401`, `D404`, `D406`, `D407`,
  `D408`, `D409`, and `D413`; it therefore disables `D400`, `D401`, and `D404` while
  enabling `D405`, `D415`, and `D417`. Re-enable excluded rules only with fully qualified
  codes such as the house `extend-select = ["D400", "D401", "D404"]`, not with broad
  prefixes. `D420` is preview-only and enforces only the relative order of `Args`,
  `Returns`/`Yields`, and `Raises` under the Google convention.
- **`TD` (flake8-todos) and TODO format:** If you select the `TD` family, use the house
  `# TODO(<owner>): <issue-link> — <explanation>` format or set a project-level
  `ignore = ["TD002"]` for Google's link-only style, because Google prefers a bug or
  resource link and discourages usernames while `TD002` expects an author and `TD003` an
  issue link.

## Configuration Discovery, Probes, And Fix Safety

- **Config precedence:** `.ruff.toml` > `ruff.toml` > `pyproject.toml` (only if
  `[tool.ruff]` is present). Discovery is hierarchical per directory and does **not** merge
  parent configs unless `extend = "../pyproject.toml"` (or `extend = "../ruff.toml"`) is
  explicitly set.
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
