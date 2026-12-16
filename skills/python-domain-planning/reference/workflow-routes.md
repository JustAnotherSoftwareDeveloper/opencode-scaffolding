# Python Workflow Routes

Concrete slice blueprints for common Python engineering workflows. Apply these domain
patterns alongside `task-contract` (which owns generic vertical slicing, `dependencies`,
and `skills[]` rules). Every slice assigns `enterprise-python-writer` plus 1–2 passive
guides.

## 1. Setting Up A New Python Project (Greenfield)

Use when bootstrapping a new application, service, CLI, or library from scratch.

1. **Slice 1 — Project Scaffold, Toolchain, And Quality Gates:**
   - **Guides:** `python-tooling-guide`, `python-architecture-guide`
   - **Scope:** Initialize `pyproject.toml`, `.python-version`, `uv.lock`, `src/lib/shared/`,
     first capability skeleton or `src/<pkg>/` namespace, `tests/unit/` + `tests/integration/`,
     enterprise Ruff + Pyright/Mypy + strict pytest (`importmode = "importlib"`,
     `strict_markers = true`, `filterwarnings = ["error"]`) + coverage config, and optional
     CI / `.dockerignore` / multi-stage `Dockerfile`.
   - **Verification:** `uv sync --locked`, `uv run ruff format --check .`, `uv run ruff check .`,
     configured type checker, and a passing smoke test via `uv run pytest`.
2. **Slice 2 — First Vertical Capability + Adapter (if requested in the same effort):**
   - **Guides:** `python-architecture-guide`, `python-style-guide`
   - **Scope:** Implement the initial `src/lib/<capability>/` package, thin adapter
     (`src/cli/` or `src/api/`), composition root, and unit tests.

## 2. Building A CLI Application

Use when creating a new Python CLI or adding major command surfaces.

1. **Slice 1 — Core Capability Package (`src/lib/<capability>/`):**
   - **Guides:** `python-style-guide`, `python-architecture-guide`
   - **Scope:** Pure, CLI-free domain models, business logic, typed domain exceptions,
     `__init__.py` facade with `__all__`, and fast unit tests. Zero Click/Typer/Rich imports
     inside `src/lib/`.
   - **Shared contract to pin:** Exported capability functions/dataclasses and domain
     exception classes.
2. **Slice 2 — Thin CLI Adapter (`src/cli/`) + Entry-Point Registration:**
   - **Guides:** `python-architecture-guide`, `python-style-guide` (swap in
     `python-tooling-guide` if packaging/build config is also modified)
   - **Scope:** Thin Click/Typer command module (≤ ~80–120 lines per command file),
     `stdout` machine/JSON purity vs. `stderr` human diagnostics, `ExitCode(IntEnum)`
     mapping, `NO_COLOR`/TTY handling, 4-tier config precedence, `[project.scripts]`
     registration, and CLI integration tests (`CliRunner` / subprocess).
   - **Verification:** CLI tests, `ruff`, typecheck, and `uv run <cli-name> --help` (exits 0).

## 3. Building A Web Service, API, Or Background Worker (With Docker)

Use when standing up or extending a FastAPI/ASGI service, database layer, worker queue, or
containerized deployment.

1. **Slice 1 — Service Foundation, Config, Persistence, And Migrations:**
   - **Guides:** `python-architecture-guide`, `python-tooling-guide`
   - **Scope:** Fail-fast `pydantic-settings` config (`secrets_dir`), SQLAlchemy 2.0
     engine/session setup (`expire_on_commit=False`, `pool_pre_ping=True`, constraint naming
     conventions), Alembic async `env.py`, initial migration, and `structlog`/OpenTelemetry
     observability bootstrap.
2. **Slice 2 — Domain Capability, Repository, And Unit Of Work (`src/lib/<capability>/`):**
   - **Guides:** `python-style-guide`, `python-architecture-guide`
   - **Scope:** Pure domain models, `Protocol`-based repository/UoW contracts, service layer
     use cases, concrete SQLAlchemy repository adapter, and fast unit tests using verified
     in-memory fakes.
3. **Slice 3 — Thin ASGI Router / Worker Adapter And Composition Root:**
   - **Guides:** `python-architecture-guide`, `python-style-guide`
   - **Scope:** FastAPI `lifespan` storing pools/clients on `app.state`, `Annotated[..., Depends]`
     wiring, Pydantic v2 edge DTOs (`*Create`/`*Response`), RFC 9457 error handlers,
     `/healthz` & `/readyz`, pure ASGI middleware, or Dramatiq/Celery worker with idempotency,
     Tenacity backoff+jitter, DLQ, and `SIGTERM` drain.
4. **Slice 4 — Integration Test Harness And Production Docker Build:**
   - **Guides:** `python-testing-guide`, `python-architecture-guide`
   - **Scope:** Testcontainers Postgres + SQLAlchemy `join_transaction_mode="create_savepoint"`
     + `pytest-asyncio` 1.x loop scoping + `ASGITransport`/`TestClient` integration tests,
     multi-stage `uv` `Dockerfile` (`UV_COMPILE_BYTECODE=1`, `UV_LINK_MODE=copy`,
     `UV_PYTHON_DOWNLOADS=never`, `--locked --no-editable --no-dev`, non-root user,
     `python -Ic 'import ...'` smoke test).

## 4. Adding Or Modifying Functionality (Feature, Bugfix, Refactor)

Use for routine feature work, defect fixes, or structural refactors inside an existing repo.

- **Default to one cohesive vertical slice** when changes stay within 1–4 related files
  under one capability and share one verification suite:
  - **Guides:** `python-style-guide` (add `python-architecture-guide` only if adding a new
    capability boundary, adapter seam, async/DB/security pattern, or public API change).
  - **Scope:** Modify production code + coupled unit/regression tests (reproducing the defect
    first for bugfixes), preserving public API and typing compatibility.
  - **Verification:** Targeted `pytest`, `ruff format --check`, `ruff check`, and configured
    type checker (`pyright` / `mypy` / `ty`).
- **Split along natural Python seams** when a feature spans multiple layers (e.g., new DB
  migration + new `src/lib/<capability>/` + new API/CLI surface):
  1. Lock shared contracts (`Protocol`, models, exception classes, schema/migration).
  2. Implement `src/lib/<capability>/` + unit tests first.
  3. Wire thin adapters (`src/cli/` / `src/api/`) + integration tests second.

## 5. Architecting Or Expanding A Test Suite

Use when building a test harness, eliminating flakiness, adding Testcontainers/Hypothesis/
contract tests, or raising branch coverage.

1. **Slice 1 — Test Infrastructure, Fixtures, And Isolation Harness:**
   - **Guides:** `python-testing-guide`, `python-tooling-guide` (if editing `pyproject.toml`
     pytest/coverage/xdist config)
   - **Scope:** `tests/{unit,integration,contract}/` structure, flat `conftest.py`, strict
     pytest options (`importmode = "importlib"`, `strict_markers`, `xfail_strict`,
     `filterwarnings = ["error"]`), `pytest-asyncio` 1.x loop scopes, Testcontainers +
     `pytest-xdist` `worker_id` + SQLAlchemy savepoint rollback fixtures, `respx`/`time-machine`
     seams, and `coverage.py` branch/`sysmon` configuration.
2. **Slice 2 — Suite Authoring (Unit, Property, Contract, Integration):**
   - **Guides:** `python-testing-guide`, `python-style-guide`
   - **Scope:** Verified fakes, `polyfactory` builders, Hypothesis `@given` /
     `RuleBasedStateMachine` tests, contract tests, and behavior-focused test modules.

## 6. Managing Dependencies, Quality Tooling, Or CI Gates

Use for library selection, lockfile/manager upgrades, strict-typing/Ruff tightening, or CI
hardening. Always separate baseline linter/typecheck tightening from unrelated feature diffs
so reviews stay clean.

- **Guides:** `python-tooling-guide` (add `python-style-guide` only if the task also
  remediates Python source for newly enabled strict typing or lint rules).
- **Sequencing rule:** Update `pyproject.toml` + lockfile (`uv.lock` / `poetry.lock`) and
  confirm `uv lock --check` + `pip-audit` + full test suite pass **before** dependent
  feature slices start using the new dependency.

## 7. Packaging And Distributing A Library Or Wheel

Use when preparing a reusable Python package or installable CLI for wheel/sdist builds and
consumer distribution.

1. **Slice 1 — Package Surface And Metadata:**
   - **Guides:** `python-tooling-guide`, `python-architecture-guide`
   - **Scope:** Ensure top-level `src/<pkg_name>/` namespace (never bare `src/lib/` for
     published PyPI packages), explicit `__all__` + `py.typed`, `importlib.resources.files()`
     data loading, PEP 621/639 `pyproject.toml` metadata (`license`, `license-files`), and
     build backend (`hatchling`, `uv_build`, `maturin`, or `setuptools`).
2. **Slice 2 — Build, Archive Inspection, Clean-Venv Install, And Release Pipeline:**
   - **Guides:** `python-tooling-guide`
   - **Scope:** `uv build` / `python -m build`, inspect wheel and sdist contents (`zipfile`,
     `tarfile`, `twine check`, `check-wheel-contents`), install the built wheel into a clean
     temporary venv **outside the checkout** and run import + entry-point smoke tests, and
     configure OIDC Trusted Publishing CI.
