# uv And Workspaces

Operational mastery of `uv` for deterministic environments, universal lockfiles, multi-
package workspaces, and secure private registries — plus equivalent commands for
brownfield managers.

## Core `uv` Project Workflow

Never manually activate `.venv` (`source .venv/bin/activate`) or hand-edit `uv.lock`:

- **Bootstrap & Python pinning:** `uv init --app` (service/CLI) or `uv init --lib`
  (published library), then `uv python pin 3.12` (writes `.python-version`).
- **Declare & lock atomically:**
  - `uv add httpx pydantic` (runtime `[project.dependencies]`)
  - `uv add --dev pytest ruff pyright` (PEP 735 `[dependency-groups]` `dev`)
  - `uv add --group lint ruff` (named local PEP 735 group)
  - `uv add --optional postgres asyncpg` (published consumer extra under
    `[project.optional-dependencies]`)
  - `uv remove <pkg>` (removes declaration, updates `uv.lock`, and syncs `.venv`)
- **Inspect & upgrade surgically:**
  - `uv tree` — inspect the resolved direct + transitive dependency tree
  - `uv lock --check` — **non-mutating** CI gate verifying `uv.lock` matches `pyproject.toml`
  - `uv lock --upgrade-package <pkg>` — upgrade one package without churning unrelated pins
  - `uv export --format pylock.toml -o pylock.toml` — export standard PEP 751 `pylock.toml`
    (or `--format requirements-txt --locked` for hash-pinned pip compatibility)

## Critical `uv` Flag Semantics (`--locked` vs. `--frozen` vs. `--no-sync`)

By default, `uv run` automatically re-resolves `uv.lock` and re-syncs `.venv` if
`pyproject.toml` changed. Know the exact difference between the three guard flags:

- **`--locked` (default for CI and Docker):** Asserts `uv.lock` is up to date with
  `pyproject.toml` and fails loudly if stale, without modifying the lockfile.
- **`--frozen`:** Installs straight from `uv.lock` **without** checking whether
  `pyproject.toml` drifted (useful only when intentionally ignoring manifest edits).
- **`--no-sync`:** Runs inside the existing `.venv` without touching `uv.lock` or
  installing anything.
- **Sync defaults:** `uv sync` installs the default `dev` group automatically, does **not**
  install `[project.optional-dependencies]` extras unless `--extra <name>` or `--all-extras`
  is passed, and removes extras/dev packages when `--no-dev` is specified (production).

## Cargo-Style `uv` Workspaces

Use a workspace when multiple packages or services share internal code and compatible
dependency ranges under one root `uv.lock`:

```toml
# Root pyproject.toml
[tool.uv.workspace]
members = ["packages/*", "services/*"]
exclude = ["packages/experimental-*"]

[tool.uv.sources]
acme-core = { workspace = true }
```

- Declare internal workspace dependencies in the **importing member's** `[project.dependencies]`
  and map them via `[tool.uv.sources]` (`workspace = true`). Member-level sources override
  root sources.
- Target a specific member with `uv run --package billing-api pytest` or
  `uv sync --package billing-api --locked --no-dev`.
- Workspace members install editably inside the workspace venv; in Docker, use
  `uv sync --locked --no-install-workspace --no-dev` for the cached dependency layer and
  `--no-editable` for the final install.
- **Universal resolution caveat:** `uv` resolves across all platforms, Python versions in
  `requires-python`, extras, and workspace members simultaneously. If two sub-projects need
  incompatible major versions of a library, keep them as separate non-workspace projects.

## Supply-Chain Security In `uv`: Explicit Indexes & `exclude-newer`

- **Block dependency confusion with explicit indexes:** Never rely on blind
  `--extra-index-url` fallback ordering where a malicious public PyPI package with a higher
  version can hijack a private internal package name. Mark internal indexes `explicit = true`
  and bind internal package names explicitly in `[tool.uv.sources]`:

```toml
[[tool.uv.index]]
name = "internal"
url = "https://packages.internal.example/simple"
explicit = true

[tool.uv.sources]
acme-auth = { index = "internal" }
```

- **Supply-chain cooldown (`exclude-newer`):** Guard against freshly published compromised
  releases by configuring a cooldown window (e.g., `"7 days"` or an ISO timestamp) in
  `[tool.uv]` or on `uv lock --exclude-newer "7 days"`. Note that `exclude-newer` restricts
  package resolution, not `uv python install`.

## Brownfield Manager Equivalents

Preserve an existing repository's manager unless migration is explicitly requested:

- **Poetry:** `poetry add` / `poetry add --group dev`, `poetry check --lock` (non-mutating
  staleness check), `poetry install --sync --no-interaction`.
- **PDM:** `pdm add` / `pdm add -dG test`, `pdm lock --check`, `pdm sync --clean`.
- **pip-tools / pip:** `pip-compile --generate-hashes pyproject.toml -o requirements.txt`,
  `pip install --require-hashes --no-deps -r requirements.txt`.
