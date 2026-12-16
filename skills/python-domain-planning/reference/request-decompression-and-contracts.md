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
  `ty` and Ruff `TC` rules in `pyproject.toml` (`python-tooling-guide`) from (2) annotating
  and fixing source/tests (`python-style-guide`). On brownfield repos, plan path-scoped
  ratcheting rather than boiling the ocean in one slice.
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
