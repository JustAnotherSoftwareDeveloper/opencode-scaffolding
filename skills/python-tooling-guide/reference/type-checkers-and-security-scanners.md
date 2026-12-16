# Type Checkers And Security Scanners

Static type checking and SAST catch whole classes of production defects before tests even
run — provided you understand what each checker actually inspects and what a green exit
leaves unchecked.

## Pyright And Basedpyright

Pyright (and its stricter fork `basedpyright`) is fast, zero-plugin, and matches VS Code
Pylance diagnostics closely:

```toml
[tool.pyright]
pythonVersion = "3.12"
typeCheckingMode = "strict"     # Use "standard" + path-scoped strict=[] on legacy repos
include = ["src", "tests"]
exclude = ["**/__pycache__", ".venv", "dist", "build"]
reportUnnecessaryTypeIgnoreComment = "error"
```

- **Config precedence:** `pyrightconfig.json` **always overrides** `[tool.pyright]` in
  `pyproject.toml` (they do not merge). Passing explicit CLI paths overrides `include`.
- **`exclude` vs. `ignore` (critical distinction):** Files in `exclude` are **still
  analyzed** if transitively imported by included files (only excluded from direct
  discovery). Files in `ignore` are analyzed for types but have all diagnostics silenced.
- **Path-scoped strictness for brownfield ratcheting:** Set `typeCheckingMode = "standard"`
  globally and add new or refactored packages to `strict = ["src/lib/billing"]` so legacy
  modules do not block strict typing on new code.
- **Built-in probes and library verification:**
  - `uv run pyright --verbose` — prints the exact resolved Python environment, search
    paths, included files, and excluded paths (essential when diagnosing *"why was my file
    not checked?"*).
  - `uv run pyright --verifytypes acme_billing --ignoreexternal` — verifies PEP 561 public
    type completeness for a typed library shipping `py.typed`.
- **Exit codes:** `0` clean, `1` type errors, `2` fatal config/internal error, `3` invalid
  CLI parameters, `4` unknown/unhandled error.

## Mypy

Mypy remains ubiquitous in enterprise codebases, especially where SQLAlchemy, Pydantic, or
Django plugins are required:

```toml
[tool.mypy]
python_version = "3.12"
strict = true
mypy_path = "src"
warn_unreachable = true
warn_unused_ignores = true
enable_error_code = ["ignore-without-code", "redundant-expr", "truthy-bool"]
plugins = ["pydantic.mypy"]

[[tool.mypy.overrides]]
module = ["tests.*"]
disallow_untyped_defs = false
```

- **What mypy `--strict` does and does NOT check:**
  - Without `--strict` (or `check_untyped_defs = true`), **mypy silently skips the entire
    body of any unannotated function** — a green exit can hide glaring runtime bugs inside
    unannotated helpers.
  - `--ignore-missing-imports` silently types every unresolved import as `Any`, disabling
    all downstream checks on that library. Never enable it globally; scope
    `ignore_missing_imports = true` strictly to specific untyped third-party modules under
    `[[tool.mypy.overrides]]`.
  - **Module-level `# type: ignore` footgun:** A `# type: ignore` at the top of a file
    silences the **entire module**. Always require targeted error codes
    (`# type: ignore[arg-type]`) via `enable_error_code = ["ignore-without-code"]` and
    flag stale ignores with `warn_unused_ignores = true`.
  - **Incremental cache hygiene:** Clear `.mypy_cache` (`mypy --no-incremental`) if stale
    cache state causes phantom errors after major refactors or plugin upgrades.

## Astral `ty`

Astral's Rust-native type checker and language server (`ty`) delivers 10–100x faster
checking with first-class intersection types (`&`) and gradual narrowing. Adopt `ty` when
configured by the project (`uv run ty check`) or on greenfield teams standardizing on the
full Astral stack (`uv` + `ruff` + `ty`), keeping `pyproject.toml` `[tool.ty]` rules
pinned explicitly in CI.

## What A Green Type Check Never Proves

- Static annotations execute **zero runtime checks** on untrusted JSON, HTTP, CLI, env, or
  DB payloads — pair strict checking with Pydantic v2 / explicit boundary validation.
- `Any`, `cast(...)`, `# type: ignore`, `# pyright: ignore`, and excluded paths create
  unchecked holes; treat every suppression as a code-review item requiring a specific code
  and justification.

## Security Scanners (SAST, Secrets, And Dependency CVEs)

Layer three complementary automated security checks in CI:

1. **Static code SAST:** Ruff `S` rules (flake8-bandit) on every lint run, or standalone
   `bandit -r src/ -ll` when compliance pipelines require Bandit JSON/SARIF output.
2. **Dependency SCA:** `pip-audit` against locked requirements / environment (OSV & PyPI
   Advisory Database) to block known CVEs in direct and transitive packages.
3. **Secret scanning:** `gitleaks` or `detect-secrets` in `pre-commit` and CI to block
   accidental API keys, private keys, and tokens before they enter git history.
