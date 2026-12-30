---
name: python-domain-planning
description: "Use as a passive planning router for Python projects and centralized scripts/python/ helpers: maps workflows across user apps, services, CLIs, libraries, and repo helper scripts to slice order, contracts, operational owners, and passive Python guides."
selection:
  role: reference
  tags:
    actions: [plan Python project, route Python workflow, slice Python tasks]
    inputs: [Python project request, Python architecture goal, Python helper script request]
    outputs: [Python workflow route, Python slice plan, skill assignments]
    topics: [Python workflows, workflow decomposition, skill assignment, Python project structure]
    environments: [Python application, Python service, Python CLI, Python library, scripts/python]
    constraints: [passive planning reference]
  use_when:
    - "a request plans, decomposes, or architects work in a user Python 3.11+ project (or brownfield 3.10 maintenance)"
    - "a request plans, decomposes, or slices work for centralized helper scripts under scripts/python/ once Python is selected"
  not_for:
    - "editing Python files or running commands (use enterprise-python-writer or skill-script-python-writer)"
    - "deciding whether to offload skill behavior to a script or choosing Python vs. Node/TypeScript vs. Bash (use skill-architect)"
    - "single-topic architecture guidance without slicing or workflow assignment (use python-architecture-guide)"
  supports: [breakdown-tasks, plan-writer, proposal]
class: planning
---

# Python Project And Script Router

Passive two-branch workflow router for planning and decomposing work across **user Python
3.11+ projects** (`enterprise-python-writer`) and **centralized OpenCode helper scripts
under `scripts/python/`** (`skill-script-python-writer`). Pair this router with
`task-contract` for generic slicing and handoff rules, and with
`planning-pipeline-architecture` for upstream stage selection.

**Authority split:** `skill-architect` owns script-offloading criteria, centralized-only
placement rules, and runtime escalation (Python vs. Bun/TypeScript vs. Bash). Once Python
is selected, this router owns vertical slicing, contract pinning, and guide assignment.

## Branch Selection And 7-Skill Family Map

Keep every Python execution slice at **strictly 1 operational owner plus 1–2 passive
documentation guides** (within `task-contract`'s 0–3 documentation cap and
`schemas/task-packet.schema.json` `maxItems: 4`):

- **Unified Planning Router — `python-domain-planning` (`planning`):** This two-branch
  router mapping Python workflows to slices, contracts, and skill assignments.
- **User Project Operational Owner — `enterprise-python-writer` (`operation`):** Owns
  user Python applications, services, CLIs, libraries, and monorepos — greenfield setup,
  production code, tests, quality gates, dependency/lockfile changes, Dockerfiles, and
  packaging/distribution verification.
- **Repository Script Operational Owner — `skill-script-python-writer` (`operation`):**
  Owns OpenCode's centralized helper scripts under `scripts/python/` — `src/lib/`
  capabilities, thin Click `src/cli/` adapters, `[project.scripts]` registration,
  layered pytest suites, and 100% unit branch coverage.
- **Shared Passive Documentation Guides (valid with either owner):**
  - `python-style-guide` (`documentation`) — Code-level enterprise Python craft: module
    structure, enums, dataclasses/Pydantic boundaries, modern typing, errors,
    async/logging idioms, Google docstrings, code-level pytest craft, and anti-LLM-slop
    rules.
  - `python-architecture-guide` (`documentation`) — System architecture:
    `src/lib/<capability>/` + thin adapter topology, CLIs, FastAPI/ASGI services,
    SQLAlchemy 2.0/Alembic migrations, background workers/resilience, runtime/concurrency
    mechanics, OpenTelemetry/structlog observability, security, and multi-stage `uv`
    Dockerfiles.
  - `python-tooling-guide` (`documentation`) — Toolchain, dependency governance, and
    delivery: `uv` and workspaces, library selection and pinning, Ruff, Pyright/Mypy/`ty`,
    `hatchling`/`uv_build`/native builds, CI/`pre-commit`, clean-wheel verification, and
    OIDC Trusted Publishing.
  - `python-testing-guide` (`documentation`) — Test suite architecture: test layers and
    verified fakes, `conftest.py`/factories, Testcontainers + SQLAlchemy savepoint
    rollbacks, `pytest-asyncio` 1.x + `pytest-xdist`, Hypothesis/contract/mutation
    testing, and branch coverage/CI matrices.

## Quick Workflow Routing

### User Python Project Routes (`enterprise-python-writer`)

- **Setting up a new Python project:** `python-tooling-guide` + `python-architecture-guide`
  on scaffold/toolchain slices; `python-architecture-guide` + `python-style-guide` on the
  first vertical capability + adapter slice
- **Building a CLI application:** `python-style-guide` + `python-architecture-guide` (swap
  in `python-tooling-guide` on packaging/entry-point slices)
- **Building a web service, API, or worker (with Docker):** `python-architecture-guide` +
  `python-tooling-guide` on scaffold/config/persistence slices; `python-style-guide` +
  `python-architecture-guide` on capability and adapter slices (swap in
  `python-testing-guide` with `python-architecture-guide` on integration test and Docker
  slices)
- **Adding or modifying functionality (feature, bugfix, refactor):** `python-style-guide`
  (add `python-architecture-guide` only when introducing a new capability or adapter seam;
  for multi-layer splits, use the 3-step guide assignment in
  `reference/workflow-routes.md`)
- **Architecting or expanding a test suite:** `python-testing-guide` +
  `python-tooling-guide` on test infrastructure/config slices; `python-testing-guide` +
  `python-style-guide` on suite authoring slices
- **Managing dependencies, quality tooling, or CI gates:** `python-tooling-guide` (add
  `python-style-guide` when remediating source or tests for newly enabled rules)
- **Packaging and distributing a library or wheel:** `python-tooling-guide` (add
  `python-architecture-guide` when defining or changing the public package namespace)

### Centralized `scripts/python/` Routes (`skill-script-python-writer`)

- **New capability + thin Click CLI:** `python-style-guide` + `python-architecture-guide`
  on `src/lib/<capability>/`; `python-architecture-guide` + `python-tooling-guide` on
  `src/cli/` + `[project.scripts]` (swap in `python-testing-guide` on contract or
  integration fixture slices)
- **CLI or library feature, bugfix, or refactor:** `python-style-guide` (add
  `python-architecture-guide` when changing Layer 0 boundaries or CLI contracts; pair
  `python-testing-guide` + `python-architecture-guide` on multi-layer `src/cli/` slices)
- **Schema or boundary hardening:** `python-architecture-guide` + `python-style-guide` on
  validation and Layer 0 seams; `python-testing-guide` + `python-style-guide` on boundary
  and contract test slices
- **Test suite and contract verification:** `python-testing-guide` + `python-style-guide`
  (swap in `python-tooling-guide` when editing `pyproject.toml` pytest or coverage config)
- **Tooling, packaging, or gate update:** `python-tooling-guide` (add `python-style-guide`
  when remediating source or tests for newly enabled Ruff or Pyright rules)

## Default Precedence And Layout Posture

- **Brownfield first:** Preserve an existing repository's package manager (`poetry`, `pdm`,
  `pip-tools`, `uv`), layout, type checker, and compatibility promises unless migration is
  explicitly requested. Note Python 3.10 deltas (`tomllib`, `TaskGroup`, `Self`, `StrEnum`,
  `ExceptionGroup` unavailable) when working in legacy 3.10 repos.
- **User-project greenfield default:** Use `uv` + `pyproject.toml` + standalone
  `ruff.toml` (house convention) + `src/lib/<capability>/` (explicit `__init__.py` /
  `__all__` facades and focused submodules) + minimal `src/lib/shared/` + thin adapters
  (`src/cli/`, `src/api/`, `src/workers/`). For publishable PyPI/index libraries, namespace
  under `src/<pkg_name>/` to prevent `site-packages` collisions.
- **Centralized `scripts/python/` layout:** Use `uv` + standalone `ruff.toml` +
  `src/lib/<capability>/` with **named Layer 0 module and packages** (`lib.errors`,
  `lib.fs`, `lib.markdown`, `lib.json_schema`) and **zero `shared/` grab-bag**, keeping CLI
  transport (`ExitCode`, `OutputFormat`, stderr formatting) in `src/cli/runtime.py` and
  thin Click adapters in `src/cli/<snake_name>.py` (see
  `python-architecture-guide -> reference/project-layout-and-composition.md`).

## Reference Files

- [Workflow Routes](reference/workflow-routes.md) — Concrete vertical slice order,
  per-slice guide assignments, shared contracts, and verification commands for all seven
  user-project workflows and all five `scripts/python/` workflows.
- [Request Decompression And Contracts](reference/request-decompression-and-contracts.md) —
  Unpacking ambiguous Python requests into concrete scope boundaries, the six artifact and
  evidence layers, and what user-project and `scripts/python/` task contracts must pin.
