---
name: python-testing-guide
description: "Use as passive guidance for enterprise Python 3.11+ test suite architecture: test layers and verified fakes, conftest/factories, Testcontainers + SQLAlchemy savepoints, pytest-asyncio 1.x, pytest-xdist, Hypothesis/contract/mutation testing, and branch coverage."
selection:
  role: reference
  tags:
    actions: [architect Python tests, design pytest suite, configure integration tests, configure coverage]
    inputs: [Python test suite, integration test requirements, coverage config]
    outputs: [enterprise Python test architecture guidance]
    topics: [pytest architecture, Testcontainers, SQLAlchemy savepoints, pytest-asyncio, pytest-xdist, Hypothesis, coverage]
    environments: [Python application, Python service, Python CLI, Python library, scripts/python]
    constraints: [passive reference, preserve existing suite conventions unless migrating]
  use_when:
    - "architecting a Python test suite, integration/async/parallel harness, property/contract/mutation tests, or coverage"
  not_for:
    - "code-level assertion, pytest.raises, or single-test craft (use python-style-guide)"
    - "uv, Ruff, Pyright, Mypy, or wheel build tooling (use python-tooling-guide)"
    - "high-level production service, CLI, database, or Docker architecture (use python-architecture-guide)"
  supports: [enterprise-python-writer, skill-script-python-writer]
class: documentation
---

# Enterprise Python Testing Architecture Guide

Passive architectural reference for designing fast, deterministic, scalable `pytest`
suites across unit, integration, contract, property-based, async, and parallel layers.

For code-level test craft (AAA readability, narrow `pytest.raises`, `monkeypatch` binding
hygiene, `create_autospec`, safe `@pytest.mark.parametrize`), load `python-style-guide`
and consult `python-style-guide -> reference/testing-best-practices.md`.

## Reference Files

- [Test Architecture And Layers](reference/test-architecture-and-layers.md) — Test
  pyramid/trophy boundaries (`tests/{unit,integration,contract,e2e}`), verified in-memory
  fakes vs. real infrastructure, anti-over-mocking rules, strict `pyproject.toml` pytest
  config (`--import-mode=importlib` in `addopts`, `strict_markers`, `strict_config`, `xfail_strict`,
  `filterwarnings = ["error"]`), and plugin discovery traps.
- [Fixtures, Conftest, And Factories](reference/fixtures-conftest-and-factories.md) — Flat
  `conftest.py` hierarchies, narrowest fixture scope discipline, `autouse` boundaries,
  `yield` teardown safety, typing-aware object factories (`polyfactory`, `factory_boy`),
  and low-churn snapshot testing.
- [Databases And External Seams](reference/databases-and-external-seams.md) — Hermetic
  boundary testing with Testcontainers (`PostgresContainer`), SQLAlchemy 2.0
  `join_transaction_mode="create_savepoint"` rollback isolation, Alembic migration tests,
  HTTP seams (`respx`, `pytest-httpserver`), FastAPI `TestClient` / `ASGITransport`,
  clock freezing (`time-machine`), and `tmp_path` isolation.
- [Async And Parallel Testing](reference/async-and-parallel-testing.md) — `pytest-asyncio`
  1.x loop-scope configuration (`asyncio_default_test_loop_scope` and
  `asyncio_default_fixture_loop_scope` replacing the removed `event_loop` fixture), `anyio`
  parametrization, cancellation/timeout tests, `pytest-xdist` (`-n auto`) `worker_id`
  container/DB isolation + `FileLock`, and flaky-test detection (`pytest-randomly`).
- [Property, Contract, And Mutation Testing](reference/property-contract-and-mutation-testing.md) —
  Property-based testing with Hypothesis (`@given`, `@st.composite`, CI profiles,
  `RuleBasedStateMachine` stateful testing), API/schema contract testing (`schemathesis`,
  Pydantic wire contracts, Pact-Python), and mutation testing (`mutmut`).
- [Coverage And CI Verification](reference/coverage-and-ci-verification.md) — Meaningful
  `coverage.py` branch measurement (`branch = true`, `core = "sysmon"` vs. `ctrace`,
  `parallel = true` + `coverage combine`, `source` vs. `include`, `exclude_also`,
  denominator drift triage), `diff-cover` ratcheting, `capsys`/`capfd`/`caplog`,
  `register_assert_rewrite`, and multi-version CI matrices.
