# Request Decompression And Contracts

Use this guide when a Python request compresses multiple architectural choices into a short
phrase, or when deciding what `planningContext.sharedContracts`, per-task `contracts`, and
`verification` must lock down.

## Decompressing Ambiguous Python Requests

Before slicing, clarify or make explicit assumptions (recorded in `planningContext.assumptions`)
whenever a request uses broad shorthand:

- **"Make it production ready":** Unpack which concerns are actually in scope — (a) code/error
  hardening & timeouts (`python-style-guide` + `python-architecture-guide`), (b) structured
  logging/OpenTelemetry & health probes (`python-architecture-guide`), (c) multi-stage `uv`
  Dockerfile & `secrets_dir` config (`python-architecture-guide`), (d) CI lint/typecheck/
  `pip-audit`/SBOM gates (`python-tooling-guide`), or (e) integration/Testcontainers suite
  (`python-testing-guide`). Split distinct seams into ordered slices rather than one giant
  monolith.
- **"Add strict typing and make it pass":** Separate (1) configuring `pyright`/`mypy --strict`/
  `ty` and Ruff `TC` rules in standalone `ruff.toml` (or existing `[tool.ruff]` in
  `pyproject.toml`) (`python-tooling-guide`) from (2) annotating and fixing source/tests
  (`python-style-guide`). On brownfield repos, plan path-scoped ratcheting rather than
  boiling the ocean in one slice.
- **"Migrate to `uv`":** Separate (1) replacing manifest/lockfile/CI commands (`pyproject.toml`,
  PEP 735 `[dependency-groups]`, `uv.lock`, GitHub Actions) (`python-tooling-guide`) from
  (2) switching build backend (`hatchling`/`uv_build`) or Dockerfiles (`python-architecture-guide`).
- **"Containerize the app":** Confirm runtime entrypoint (FastAPI/Uvicorn, CLI, or worker),
  how secrets enter (`secrets_dir="/run/secrets"` vs. env), whether Alembic migrations run
  as an isolated init/pre-deploy job (never inside web worker startup), and whether a
  non-root multi-stage `uv` build with import smoke test is expected.
- **"Fix flaky tests" or "improve test coverage":** Separate diagnosing/fixing isolation
  leaks (`pytest-randomly`, `pytest-xdist` `worker_id`, `pytest-asyncio` 1.x loop scopes,
  savepoint rollbacks) (`python-testing-guide`) from fixing exposed production defects
  (`python-style-guide`).
- **"Package and release":** Separate local metadata/build/clean-wheel verification
  (`python-tooling-guide`) from external PyPI publication (require explicit user sign-off
  before any external upload; prefer OIDC Trusted Publishing over static tokens).

## Six Distinct Artifact And Evidence Layers

Keep these layers distinct when specifying `verification` commands in task packets — a green
result at an earlier layer never proves a later layer:

1. **Declaration (`pyproject.toml`):** `requires-python`, dependencies, extras, PEP 735
   groups, entry points, and build backend. Declaring `>=3.11` is a floor, not a tested matrix.
2. **Resolution and Lock (`uv.lock`, `poetry.lock`, `pylock.toml`):** Reproducible resolved
   graph and hashes. Verify currentness with `uv lock --check` (non-mutating), not by assuming.
3. **Installed Environment (`.venv` / container):** What one interpreter actually has
   installed. Confirm active interpreter and imported path (`python -c "import sys, pkg; ..."`).
4. **Static Checks (`ruff`, `pyright`/`mypy`/`ty`, `pip-audit`):** Covers only the configured
   paths, rule selection, and strictness mode — annotations do not validate runtime inputs.
5. **Test And Coverage Runs (`pytest`, `coverage.py`):** Proves only collected assertions and
   executed arcs in the measured universe; checkout/editable runs hide missing package data.
6. **Built Artifact And Clean Consumer Install (wheel/sdist):** Proves archive membership
   (`py.typed`, package data, metadata) and consumer importability/entry points only when
   installed from the built wheel into a fresh venv outside the checkout.

## What Python Contracts Must Pin

Populate `planningContext.sharedContracts` and per-task `contracts` with concrete facts:

- **Runtime & Toolchain:** Minimum `requires-python`, active package manager (`uv`, `poetry`,
  `pip`), build backend (`hatchling`, `uv_build`, `setuptools`, `maturin`), and type checker.
- **Package & Module Boundaries:** Top-level layout (`src/lib/<capability>/` + `src/cli/` or
  `src/<pkg>/`), public `__init__.py` exports (`__all__`), and allowed dependency direction
  (adapters import `src/lib/`; `src/lib/` never imports adapters).
- **Public Signatures & Data Contracts:** Exact function/method/Protocol signatures, domain
  dataclasses/enums, Pydantic edge DTOs (`extra="forbid"` where strict), domain exception
  types, CLI flags/exit codes/JSON schema, or HTTP endpoints/status codes.
- **Database & Async Invariants:** Migration expand-contract rules, `lock_timeout` /
  `CONCURRENTLY` requirements for Postgres, timeout/retry/idempotency guarantees, and
  lifespan/shutdown cleanup contracts.
- **Runnable Verification Commands:** Exact repo-root commands (`uv run ruff format --check .`,
  `uv run ruff check .`, `uv run pyright` or `mypy`, `uv run pytest ...`, `uv lock --check`,
  `uv build` + clean-venv smoke test) with explicit pass criteria.

## What `scripts/python/` Contracts Must Pin

Apply after `skill-architect` selects Python (see `SKILL.md` authority split). Pin these
workspace-specific contracts in `planningContext.sharedContracts` and per-task `contracts`:

- **Runtime, Typing, And Toolchain Baselines:** `requires-python = ">=3.12"`, standalone
  `ruff.toml`, strict `pyrightconfig.json` (`"typeCheckingMode": "strict"`,
  `"include": ["src", "tests"]`), and `hatchling` build backend.
- **Frozen CLI Contracts:** Exact kebab-case command name, arguments and options,
  `stdout` machine-output format (and JSON schema if emitted) vs. `stderr` diagnostics,
  and `ExitCode` mappings owned by `src/cli/runtime.py` (`OutputFormat`, error formatting,
  exit status codes). State which existing flags, payloads, and packaged schema paths must
  remain unchanged.
- **Named Layer 0 And Acyclic Package Boundaries:** Which existing Layer 0 module and
  packages (`lib.errors`, `lib.fs`, `lib.markdown`, `lib.json_schema`) and domain
  capabilities under `scripts/python/src/lib/<capability>/` are reused or extended. Enforced
  via `ruff.toml` `TID251` (`lib.shared`, `yaml.load`, `pkg_resources` bans) and
  `tests/contract/test_architecture_boundaries.py` (full Layer 0–4 acyclic matrix,
  `shared`/`utils`/`helpers`/`common` grab-bag ban, facade-only imports, and
  `click`/`yaml`/`jsonschema` isolation). Use explicit PEP 484 `__init__.py` re-exports
  (`from .mod import Sym as Sym` and `__all__`; `src/lib/py.typed` provides the PEP 561
  marker), with zero `click` imports and zero `SystemExit()`/`print()` calls inside
  `src/lib/`.
- **Entry-Point Registration And Dependencies:** Exact `[project.scripts]` mapping in
  `scripts/python/pyproject.toml` (`<kebab-name> = "cli.<snake_name>:main"`), fixed
  `[tool.hatch.build.targets.wheel]` `packages = ["src/cli", "src/lib"]`, and explicit
  authorization for any new third-party dependency beyond the current `pyproject.toml` set.
- **Test Classification And 100% Unit Branch Coverage:** Every test carries exactly one
  primary marker (`@pytest.mark.unit`, `@pytest.mark.integration`, or
  `@pytest.mark.contract`) enforced by `scripts/python/tests/conftest.py`. Focused runs
  pass `--no-cov`; the unit gate runs with `--import-mode=importlib` and enforces
  `--cov-fail-under=100` branch coverage over `cli` and `lib`.
- **Verification Commands (Repo Root):** Cite `make check-python` for full close-out or
  the exact `--directory scripts/python` commands (`uv run --directory scripts/python ruff
  format --check src tests`, `ruff check src tests`, `pyright`,
  `COVERAGE_FILE=.coverage.unit uv run --directory scripts/python pytest -c pyproject.toml
  -o addopts= --import-mode=importlib tests -m unit --cov=cli --cov=lib
  --cov-config=pyproject.toml --cov-report=term-missing --cov-fail-under=100 -q`,
  `pytest -q`, and `<kebab-name> --help` exiting `0`). Always use `--directory
  scripts/python` rather than `--project scripts/python` for pytest so unrelated repo tests
  are not collected.
