---
name: python-domain-planning
description: "Use as a passive planning router for Python projects: maps Python workflows (project setup, CLI, web service/Docker, features, tests, tooling, packaging) to slice order, contracts, enterprise-python-writer, and passive Python guides."
selection:
  role: reference
  tags:
    actions: [plan Python project, route Python workflow, slice Python tasks]
    inputs: [Python project request, Python architecture goal]
    outputs: [Python workflow route, Python slice plan, skill assignments]
    topics: [Python domain planning, Python workflows, skill routing, Python project structure]
    environments: [Python application, Python service, Python CLI, Python library]
    constraints: [passive planning reference, no side effects]
  use_when:
    - "a request plans, decomposes, or architects work in a Python 3.11+ project"
  not_for:
    - "editing Python files, running commands, or authoring repository scripts under scripts/python/"
  supports: [breakdown-tasks, plan-writer, proposal]
class: planning
---

# Python Domain Planning Router

Passive workflow router for planning and decomposing work in user Python 3.11+ applications,
services, CLIs, libraries, and monorepos. Pair this router with `task-contract` for generic
slicing and handoff rules, and with `planning-pipeline-architecture` for upstream stage
selection.

Repository-local deterministic helper scripts under `scripts/python/` follow their own
contract and belong to `skill-script-python-writer`, not to this family.

## Python Skill Family Map

Assign user Python execution tasks to one operational owner plus the **1–2 passive
documentation guides** that match the slice's abstraction level (staying within
`task-contract`'s 0–2 documentation cap):

- **`enterprise-python-writer` (`operation`):** Sole operational owner for user Python
  projects — handles greenfield setup, production code, tests, quality gates, dependency
  and lockfile changes, Dockerfiles, and packaging/distribution verification.
- **`python-style-guide` (`documentation`):** Code-level enterprise Python craft — module
  structure, enums, dataclasses/Pydantic boundaries, modern typing, errors, async/logging
  idioms, code-level pytest best practices, and anti-LLM-slop rules.
- **`python-architecture-guide` (`documentation`):** High-level system architecture —
  `src/lib/<capability>/` + thin adapter topology, CLIs, FastAPI/ASGI services, SQLAlchemy
  2.0/Alembic migrations, background workers/resilience, runtime/concurrency mechanics,
  OpenTelemetry/structlog observability, security, and multi-stage `uv` Dockerfiles.
- **`python-tooling-guide` (`documentation`):** Toolchain, dependency governance, and
  delivery — `uv` and workspaces, library selection and pinning, Ruff, Pyright/Mypy/`ty`,
  `hatchling`/`uv_build`/native builds, CI/`pre-commit`, clean-wheel verification, and OIDC
  Trusted Publishing.
- **`python-testing-guide` (`documentation`):** High-level test suite architecture — test
  layers and verified fakes, `conftest.py`/factories, Testcontainers + SQLAlchemy savepoint
  rollbacks, `pytest-asyncio` 1.x + `pytest-xdist`, Hypothesis/contract/mutation testing,
  and branch coverage/CI matrices.

## Quick Workflow Routing

Route each workflow slice to `enterprise-python-writer` plus these default passive guides:

- **Setting up a new Python project:** `python-tooling-guide` + `python-architecture-guide`
- **Building a CLI application:** `python-architecture-guide` + `python-style-guide` (use
  `python-tooling-guide` on packaging/entry-point slices)
- **Building a web service, API, or worker (with Docker):** `python-architecture-guide` +
  `python-style-guide` (use `python-testing-guide` on integration/contract test slices)
- **Adding or modifying functionality (feature, bugfix, refactor):** `python-style-guide`
  (add `python-architecture-guide` only when introducing a new capability or adapter seam)
- **Architecting or expanding a test suite:** `python-testing-guide` + `python-style-guide`
- **Managing dependencies, quality tooling, or CI gates:** `python-tooling-guide`
- **Packaging and distributing a library or wheel:** `python-tooling-guide` (add
  `python-architecture-guide` when defining or changing the public package namespace)

## Default Precedence And Layout Posture

- **Brownfield first:** Preserve an existing repository's package manager (`poetry`, `pdm`,
  `pip-tools`, `uv`), layout, type checker, and compatibility promises unless migration is
  explicitly requested. Note Python 3.10 deltas (`tomllib`, `TaskGroup`, `Self`, `StrEnum`,
  `ExceptionGroup` unavailable) when working in legacy 3.10 repos.
- **Greenfield default:** Use `uv` + `pyproject.toml` + `src/lib/<capability>/` (shared
  capability packages with explicit `__init__.py` / `__all__` facades and small focused
  submodules) + `src/lib/shared/` + thin adapters (`src/cli/`, `src/api/`, `src/workers/`).
  For publishable PyPI/index libraries, namespace under `src/<pkg_name>/` (preventing
  `site-packages` collisions) with the same internal capability structure.

## Reference Files

- [Workflow Routes](reference/workflow-routes.md) — Concrete vertical slice order, per-slice
  guide assignments, shared contracts, and close-out verification for all seven Python
  workflows.
- [Request Decompression And Contracts](reference/request-decompression-and-contracts.md) —
  Unpacking ambiguous Python requests into concrete scope boundaries, the six artifact and
  evidence layers, and what Python task contracts must pin.
