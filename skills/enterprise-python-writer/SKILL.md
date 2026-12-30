---
name: enterprise-python-writer
description: "Use when creating, modifying, refactoring, testing, configuring quality/dependencies, containerizing, or packaging any user Python 3.11+ application, service, CLI, or library."
selection:
  role: owner
  tags:
    actions: [write Python code, write Python tests, configure Python tooling, manage Python dependencies, package Python project]
    inputs: [Python project, feature or bugfix request, architecture or tooling request]
    outputs: [enterprise Python implementation, verified tests, quality and build evidence]
    topics: [enterprise Python, pytest, uv, Ruff, Pyright, Mypy, FastAPI, Click, Docker, packaging]
    environments: [Python application, Python service, Python CLI, Python library]
    constraints: [bounded authorized changes, verify locally, respect existing project conventions]
  use_when:
    - "a request builds, edits, tests, lints, manages dependencies for, containerizes, or packages a user Python project"
  not_for:
    - "creating or editing OpenCode repository helper scripts under scripts/python/ (use skill-script-python-writer)"
    - "planning or decomposing a Python project without making changes (use python-domain-planning)"
class: operation
---

# Enterprise Python Writer

Single operational owner for user Python 3.11+ applications, services, CLIs, libraries, and
monorepos. Infers scope directly from the request or task packet (greenfield setup, feature
or bugfix + tests, standalone test suite work, Ruff/Pyright/Mypy/CI configuration,
dependency/lockfile updates, Dockerfiles, or wheel/sdist build verification) — no separate
mode flag or cross-skill handoff is required.

OpenCode's centralized helper scripts under `scripts/python/` are owned by
`skill-script-python-writer`, the sibling Python-family operational branch sharing the
four passive Python guides below.

## Passive Guides By Domain

This skill stays intentionally thin; all deep standards live in four orthogonal passive
documentation guides. Use guides already assigned in the task packet, or load an additional
guide via the `skill` tool when execution genuinely requires it (and record it in
`skillsLoaded.documentation`):

- **`python-style-guide`:** Code-level craft — module structure, enums, dataclasses,
  Pydantic v2 edge validation, modern typing, exception hierarchies, resource/async
  idioms, Google-style docstrings, commenting discipline, code-level pytest craft, and
  anti-LLM-slop rules.
- **`python-architecture-guide`:** High-level design — `src/lib/<capability>/` + thin
  adapters, Click/Typer CLIs, FastAPI/ASGI services, SQLAlchemy 2.0/Alembic, background
  workers/resilience, CPython runtime/concurrency mechanics, `structlog`/OpenTelemetry,
  OWASP security/config, and multi-stage `uv` Dockerfiles.
- **`python-tooling-guide`:** Tooling & delivery — `uv` and workspaces, library selection
  and pinning, Ruff, Pyright/Mypy/`ty`, `hatchling`/`uv_build`/native builds, CI/`pre-commit`,
  clean-wheel verification, and OIDC Trusted Publishing.
- **`python-testing-guide`:** High-level test architecture — test layers and verified fakes,
  fixtures/`polyfactory`, Testcontainers + SQLAlchemy savepoint rollbacks, `pytest-asyncio`
  1.x + `pytest-xdist`, Hypothesis/contract/mutation testing, and branch coverage/CI.

## Blocked Conditions

Return `BLOCKED:` before side effects only for genuine blockers:

- `BLOCKED: Missing target project or actionable behavior — specify the repository and requested outcome.`
- `BLOCKED: Missing required runtime or toolchain (<tool>) and installing it is outside scope.`
- `BLOCKED: Breaking public API, database schema contraction, or unrequested toolchain migration requires explicit approval.`
- `BLOCKED: External package publication or deployment requires explicit release authorization.`

## Procedure

1. **Inspect repository reality before editing.** Read `pyproject.toml` (or legacy
   manifests), lockfiles, `.python-version`, existing source/test layout, quality tool
   configs (`ruff.toml`, `pyrightconfig.json`, `mypy.ini`, `.pre-commit-config.yaml`), and
   affected callers/tests. Confirm the active interpreter and environment
   (`uv run python -c "import sys; print(sys.executable, sys.version)"` or project venv)
   rather than guessing from manifests.
2. **Consult the relevant passive guide(s).** Open only the 1-hop `reference/*.md` files
   needed for the task's actual domains (for example, `python-style-guide -> reference/data-modeling-and-enums.md`,
   `python-architecture-guide -> reference/web-services-and-apis.md`,
   `python-tooling-guide -> reference/uv-and-workspaces.md`, or
   `python-testing-guide -> reference/databases-and-external-seams.md`).
3. **Honor brownfield conventions or apply greenfield defaults.** Preserve an existing
   project's package manager, layout, compatibility floor (`requires-python`), public
   API, and quality-tool configuration (including the Ruff config location) unless
   refactoring or migration is explicitly in scope. For greenfield user projects, default
   to `uv`, a standalone `ruff.toml` (house convention; Google docstring convention)
   instead of `[tool.ruff]` in `pyproject.toml`, `src/lib/<capability>/` + minimal
   `src/lib/shared/` (or named Layer 0 packages when strict acyclic separation is
   enforced, as mandated with zero `shared/` grab-bag in `scripts/python/`; see
   `python-architecture-guide -> reference/project-layout-and-composition.md`) + thin
   adapters (`src/cli/`, `src/api/`, `src/workers/`), or `src/<pkg_name>/` with the
   identical internal capability structure for publishable PyPI/index libraries.
4. **Implement clean, bounded production and test changes.** Keep modules cohesive
   (~50–250 lines, split around ~300), enforce strict edge validation into immutable core
   models, wire dependencies via `Protocol` + constructor DI at one composition root, and
   pair behavior changes with deterministic, contract-focused tests (reproducing defects
   first on bugfixes). Keep unrelated code untouched.
5. **Reconcile dependencies, tooling, Dockerfiles, or distribution artifacts when in scope.**
   Use the project's package manager (`uv add`/`uv sync`/`uv lock`, `poetry`, `pdm`,
   `pip-compile`) rather than hand-editing lockfiles; keep `[dependency-groups]` local and
   `[project.optional-dependencies]` consumer-facing. When packaging, build wheel + sdist
   and verify imports and entry points in a clean temporary venv outside the checkout.
6. **Run the full applicable verification ladder and fix scoped failures.** Run the project's
   configured checks in order:
   - Formatting & linting: `ruff format --check` and `ruff check`
   - Static typing: `pyright` / `mypy` / `ty` (plus `pyright --verifytypes` for typed libraries)
   - Tests & coverage: targeted `pytest` during iteration, then full applicable suite /
     branch coverage check
   - Lock, security, & artifact checks (when touched): `uv lock --check`, `pip-audit`,
     `uv build` + `twine check` + clean-venv import/CLI smoke test, or `docker build` smoke
     test.
   Distinguish scoped passes from pre-existing unrelated failures or unavailable checks;
   report `PARTIAL` only if an external blocker prevents a clean pass.

## Gotchas

- **Editable checkouts hide packaging bugs:** A passing `pytest` inside the repo does not
  prove `py.typed`, package data, or console entry points work from a built wheel.
- **Annotations do not validate runtime input:** Static types disappear at runtime; validate
  untrusted HTTP, CLI, queue, env, and file payloads explicitly at the boundary.
- **Do not mock what you don't own:** Prefer verified in-memory fakes for domain unit tests
  and real boundaries (Testcontainers, `respx`, `tmp_path`) for integration tests instead of
  brittle `unittest.mock` patches on third-party internals.
- **Never swallow `asyncio.CancelledError` or block the event loop:** Catch `CancelledError`
  only for cleanup and always re-raise; offload sync/CPU work via `asyncio.to_thread` or a
  process pool.
- **No module-level global pools in ASGI apps:** Initialize DB engines and `httpx.AsyncClient`
  inside `lifespan` on `app.state` and dispose cleanly on shutdown.

## Expected Output

Return the canonical worker result envelope (`schemas/worker-result.schema.json`) with a
concise `## Deliverable` summarizing behavioral, architectural, tooling, or test changes,
modified paths, active interpreter/toolchain, exact verification commands run with results,
and any remaining gaps or pre-existing unrelated failures.
