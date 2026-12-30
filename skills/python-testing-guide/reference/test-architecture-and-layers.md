# Test Architecture And Layers

Design the test suite so fast unit tests verify domain invariants in milliseconds while
hermetic integration and contract tests verify real database, HTTP, CLI, and ASGI seams —
without mocking third-party internals.

## Suite Layout Mirroring `src/lib/<capability>/`

Separate fast hermetic unit tests from I/O-bound integration and contract suites by both
directory and pytest marker so developers can run `pytest -m unit` in under a second while
CI runs the full pyramid:

```text
tests/
├── conftest.py                 # Minimal root fixtures (markers, settings overrides)
├── fakes/                      # Verified in-memory fakes implementing src/lib/ Protocols
│   └── billing_fakes.py
├── factories/                  # polyfactory / factory_boy domain object builders
│   └── billing_factories.py
├── unit/                       # Pure in-memory tests (ms runtime, zero network/DB/Docker)
│   └── billing/
│       ├── test_models.py
│       └── test_service.py
├── integration/                # Real Postgres (Testcontainers), HTTP seams (respx), CLI
│   ├── conftest.py             # Container, engine, savepoint rollback fixtures
│   ├── test_billing_repository.py
│   └── test_billing_api.py
└── contract/                   # Fake-vs-Real protocol contract suites, OpenAPI, Pact
    └── test_billing_repo_contract.py
```

## The Verified-Fake Architecture (Anti-Over-Mocking)

Following Cosmic Python and Hynek Schlawack's testing principles:

- **Domain & Service Unit Tests:** Inject lightweight **in-memory fakes** (`FakeBillingRepo`,
  `FakeUnitOfWork`, `FakeClock`) that implement your `src/lib/` `Protocol`s. Tests stay
  blazingly fast, survive internal refactors, and test real state transitions.
- **Contract Tests Verify The Fakes:** Run one shared `@pytest.mark.parametrize` contract
  test suite against **both** `FakeBillingRepo` and `SqlAlchemyBillingRepo` (against real
  Postgres in Testcontainers). If the real database behaves differently from the fake, the
  contract suite catches the drift immediately.
- **Adapter Integration Tests:** Test repositories against real Postgres/Redis containers,
  HTTP clients against `respx` or `pytest-httpserver`, FastAPI routers against
  `TestClient` / `ASGITransport`, and CLIs against `CliRunner` / real subprocesses. Never
  mock `sqlalchemy.AsyncSession` or `boto3` internals.

## Strict Enterprise `pyproject.toml` Pytest Configuration

Per official `pytest` good practices, fail loudly on configuration typos, unregistered
markers, stale `xfail`s, and hidden deprecation warnings:

```toml
[tool.pytest.ini_options]
minversion = "8.0"
testpaths = ["tests"]
# 1. Fail on unregistered @pytest.mark.* typos
strict_markers = true
# 2. Fail on misspelled pytest config keys
strict_config = true
# 3. Fail when an @pytest.mark.xfail test unexpectedly passes (forces cleanup)
xfail_strict = true
# 4. Elevate all warnings (including DeprecationWarning & RuntimeWarning) to errors
filterwarnings = [
    "error",
    # Narrow third-party exemptions only with exact message & class:
    # "ignore:...:DeprecationWarning:third_party_pkg.*",
]
# 5. Prevent sys.path mutation and checkout shadowing (requires installed src/ package)
addopts = ["-ra", "--import-mode=importlib", "--strict-markers", "--strict-config"]
markers = [
    "unit: fast in-memory domain and service tests (no external I/O)",
    "integration: tests exercising real DB containers, HTTP seams, or subprocesses",
    "contract: protocol and wire-schema compatibility tests",
    "slow: long-running property or end-to-end tests",
]
```

## Discovery, Config Precedence, And Plugin Hygiene

- **Pytest does NOT merge config files:** Pytest selects the **first** match among
  `pytest.ini`, `.pytest.ini`, `pyproject.toml` (only if `[tool.pytest.ini_options]`
  exists), `tox.ini`, or `setup.cfg`, ignoring all others. Keep pytest configuration in
  `pyproject.toml` exclusively.
- **`--import-mode=importlib` (via `addopts`) vs. `prepend`:** Legacy `prepend` adds test directories to
  `sys.path`, causing filename collisions across `tests/unit/test_models.py` and
  `tests/integration/test_models.py` unless `__init__.py` exists everywhere. `importlib`
  eliminates `sys.path` pollution and works cleanly with `src/` layouts.
- **Plugin autoload isolation:** Globally installed pytest plugins in developer
  environments can alter collection or behavior silently. In hermitic CI troubleshooting,
  run `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -p pytest_asyncio -p pytest_cov ...` to load
  only declared plugins explicitly.
- **Always invoke pytest via the project environment:** Run `uv run pytest` (or
  `python -m pytest`) so the project's installed package and interpreter are exercised.
