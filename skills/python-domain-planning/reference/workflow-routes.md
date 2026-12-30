# Python Workflow Routes

Concrete slice blueprints for user Python project workflows (`enterprise-python-writer`,
sections 1–7) and centralized OpenCode helper scripts (`skill-script-python-writer`,
section 8). Apply these domain patterns alongside `task-contract` (which owns generic
vertical slicing, `dependencies`, and `skills[]` rules). Every slice assigns strictly
1 operational owner plus 1–2 passive Python guides.

## 1. Setting Up A New Python Project (Greenfield)

Use when bootstrapping a new application, service, CLI, or library from scratch.

1. **Slice 1 — Project Scaffold, Toolchain, And Quality Gates:**
   - **Guides:** `python-tooling-guide`, `python-architecture-guide`
   - **Scope:** Initialize `pyproject.toml`, `.python-version`, `uv.lock`, minimal
     `src/lib/shared/`, first capability skeleton or `src/<pkg>/` namespace,
     `tests/unit/` + `tests/integration/`, standalone `ruff.toml` (house convention) +
     Pyright/Mypy + strict pytest (`addopts = "--import-mode=importlib"`,
     `strict_config = true`, `strict_markers = true`, `filterwarnings = ["error"]`) +
     coverage config, and optional CI / `.dockerignore` / multi-stage `Dockerfile`.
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
   - **Scope:** Add and lock service/driver/migration dependencies in
     `pyproject.toml`/`uv.lock`, configure fail-fast `pydantic-settings` (`secrets_dir`),
     SQLAlchemy 2.0 engine/session setup (`expire_on_commit=False`, `pool_pre_ping=True`,
     constraint naming conventions), Alembic async `env.py`, initial migration, and
     `structlog`/OpenTelemetry observability bootstrap.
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
  1. Lock shared contracts (`Protocol`, models, exception classes, schema/migration) —
     `python-architecture-guide`.
  2. Implement `src/lib/<capability>/` + unit tests first — `python-style-guide`.
  3. Wire thin adapters (`src/cli/` / `src/api/`) + integration tests second —
     `python-architecture-guide`, `python-testing-guide`.

## 5. Architecting Or Expanding A Test Suite

Use when building a test harness, eliminating flakiness, adding Testcontainers/Hypothesis/
contract tests, or raising branch coverage.

1. **Slice 1 — Test Infrastructure, Fixtures, And Isolation Harness:**
   - **Guides:** `python-testing-guide`, `python-tooling-guide` (if editing `pyproject.toml`
     pytest/coverage/xdist config)
   - **Scope:** `tests/{unit,integration,contract}/` structure, flat `conftest.py`, strict
     pytest options (`addopts = "--import-mode=importlib"`, `strict_config = true`,
     `strict_markers = true`, `xfail_strict = true`, `filterwarnings = ["error"]`),
     `pytest-asyncio` 1.x loop scopes, Testcontainers + `pytest-xdist` `worker_id` +
     SQLAlchemy savepoint rollback fixtures, `respx`/`time-machine` seams, and
     `coverage.py` branch/`sysmon` configuration.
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

## 8. Centralized `scripts/python/` Workflows (`skill-script-python-writer`)

Once `skill-architect` selects Python (see `SKILL.md` authority split), apply these
five blueprints for `scripts/python/`. Every slice assigns `skill-script-python-writer`
plus **1–2 passive Python guides**. Run commands from the repository root with
`--directory scripts/python` or `make check-python`.

### New Capability + Thin Click CLI

Use when adding a new `src/lib/<capability>/` package and a new kebab-case console entry
point under `src/cli/`.

1. **Slice 1 — Capability Package (`src/lib/<capability>/`) + Unit Tests:**
   - **Guides:** `python-style-guide`, `python-architecture-guide`
   - **Scope:** Reuse existing Layer 0 module and packages (`lib.errors`, `lib.fs`,
     `lib.markdown`, `lib.json_schema`). Implement pure, Click-free domain models, typed
     exceptions, explicit PEP 484 `__init__.py` facade (`from .mod import Sym as Sym` and
     `__all__`; `src/lib/py.typed` provides the PEP 561 marker), and `@pytest.mark.unit`
     tests at 100% branch coverage.
   - **Shared contract to pin:** Exported capability signatures, immutable dataclasses/
     enums, domain exception types, and acyclic Layer 0–4 dependency direction.
2. **Slice 2 — Thin Click Adapter (`src/cli/<snake_name>.py`), Registration, And CLI Tests:**
   - **Guides:** `python-architecture-guide`, `python-tooling-guide` (swap in
     `python-testing-guide` when adding contract or integration fixture harnesses)
   - **Scope:** Add a thin Click adapter using `src/cli/runtime.py` (`ExitCode`,
     `OutputFormat`, error formatting, JSON serialization), register
     `<kebab-name> = "cli.<snake_name>:main"` under `[project.scripts]` in
     `scripts/python/pyproject.toml` (`packages = ["src/cli", "src/lib"]` stays fixed),
     run `uv sync --directory scripts/python`, and add `@pytest.mark.integration` /
     `@pytest.mark.contract` CLI tests.
   - **Verification:** `make check-python` and
     `uv run --directory scripts/python <kebab-name> --help` (exits `0`).

### CLI Or Library Feature, Bugfix, Or Refactor

Use for routine enhancements, defect fixes, or internal refactors inside existing
`scripts/python/` packages.

- **Single cohesive slice** when changes stay inside one capability or adapter:
  - **Guides:** `python-style-guide` (add `python-architecture-guide` only when changing
    Layer 0 boundaries, public facades, or frozen CLI/JSON/exit-code contracts).
  - **Scope:** Update production modules plus coupled unit/regression tests (reproducing
    the defect first for bugfixes) while preserving unrelated CLI flags, stdout shapes,
    and packaged schema paths.
  - **Verification:** Focused `pytest --no-cov`, then `make check-python`.
- **Two-slice split** when a feature crosses `src/lib/` and `src/cli/` contracts:
  1. **Slice 1 — `src/lib/` logic + unit tests:** `python-style-guide`
  2. **Slice 2 — `src/cli/` wiring + integration tests:** `python-architecture-guide`,
     `python-testing-guide`

### Schema Or Boundary Hardening

Use when tightening input validation, `lib.json_schema` checks, `src/cli/runtime.py`
error/exit boundaries, or acyclic Layer 0–4 package rules.

1. **Slice 1 — Boundary Validation And Layer Enforcement:**
   - **Guides:** `python-architecture-guide`, `python-style-guide`
   - **Scope:** Enforce boundary validation into immutable core types, preserve zero
     `click` imports and zero `SystemExit()`/`print()` calls inside `src/lib/`, isolate
     cross-cutting primitives in named Layer 0 module/packages (`lib.errors`, `lib.fs`,
     `lib.markdown`, `lib.json_schema`), keep `ruff.toml` `TID251` bans (`lib.shared`,
     `yaml.load`, `pkg_resources`) intact, and preserve the full Layer 0–4 dependency and
     banned-package matrix in `tests/contract/test_architecture_boundaries.py`.
2. **Slice 2 — Boundary And Contract Test Coverage:**
   - **Guides:** `python-testing-guide`, `python-style-guide`
   - **Scope:** Add deterministic negative/edge `@pytest.mark.unit` and
     `@pytest.mark.contract` tests verifying rejection paths, exit codes, and stdout/stderr
     stream separation.
   - **Verification:** `make check-python` (100% unit branch coverage).

### Test Suite And Contract Verification

Use when adding test harnesses, eliminating flakiness, updating `tests/conftest.py` marker
enforcement, adding verified fakes, or restoring 100% unit branch coverage.

1. **Slice 1 — Test Infrastructure, Fixtures, And Fakes:**
   - **Guides:** `python-testing-guide`, `python-tooling-guide` (if editing
     `pyproject.toml` pytest or coverage configuration)
   - **Scope:** Maintain `tests/{unit,integration,contract,fakes,helpers}/` layers, single
     primary marker enforcement (`unit`, `integration`, or `contract`) in
     `tests/conftest.py`, strict pytest flags (`--import-mode=importlib`), and typed
     in-memory fakes.
2. **Slice 2 — Unit, Contract, And Integration Test Authoring:**
   - **Guides:** `python-testing-guide`, `python-style-guide`
   - **Scope:** Add behavior-focused tests preserving strict Pyright typing across `tests/`
     and honest branch coverage (`branch = true`).
   - **Verification:** `make check-python` (exits `0` with 100% unit branch coverage).

### Tooling, Packaging, Or Gate Update

Use for dependency changes, `ruff.toml` or `pyrightconfig.json` tightening,
`pyproject.toml` metadata/entry-point updates, or `Makefile` verification gate updates.

- **Guides:** `python-tooling-guide` (add `python-style-guide` only when remediating
  Python source or tests for newly enabled Ruff or strict Pyright rules).
- **Sequencing rule:** Update `pyproject.toml` / `uv.lock` / `ruff.toml` /
  `pyrightconfig.json` and confirm `make check-python` passes **before** dependent feature
  slices build on the updated toolchain or dependency. Require explicit authorization before
  adding a new third-party dependency to `scripts/python/pyproject.toml`.
