---
name: skill-script-python-writer
description: "Use when creating, editing, refactoring, or testing centralized Python helper scripts under scripts/python/, extending the Python skill family with OpenCode workspace contracts, cohesive src/lib/ packages, thin Click CLIs, and 100% unit branch coverage."
selection:
  role: owner
  tags:
    actions: [create Python script, edit Python script, refactor Python script, write Python script tests]
    inputs: [Python script requirements, existing helper script]
    outputs: [cohesive Python capability library, thin Click CLI, 100% branch-covered pytest suite]
    topics: [OpenCode skill scripts, Python CLI automation]
    environments: [scripts/python, uv, pytest]
    constraints: [centralized workspace, 100% unit branch coverage]
  use_when:
    - "a deterministic helper script or capability library under scripts/python/ must be created, edited, refactored, or tested"
  not_for:
    - "general user Python applications, libraries, or services outside scripts/python/ (use enterprise-python-writer)"
    - "scripts requiring Node/remark/TypeScript APIs (use skill-script-node-writer)"
    - "pure multi-slice planning without code edits (use python-domain-planning)"
    - "last-resort Bash 3.2 helpers under scripts/shell/ (use skill-script-bash-writer)"
class: operation
---

# Deterministic Python Script Implementation And Testing

Build, edit, refactor, or test deterministic Python helper scripts and capability
libraries under centralized `scripts/python/`. This operational branch of the Python
skill family owns OpenCode's workspace deltas; place all executable `.py` helper scripts
exclusively in `scripts/python/`, never inside `skills/<name>/` or ad-hoc folders.

## Guide Selection By Slice

Load only the 1–2 passive Python guides matching the active slice (within the 0–3
documentation budget). Never load all four guides at once.

- **New capability (`src/lib/`):** `python-style-guide`, `python-architecture-guide`
- **Thin CLI + `[project.scripts]`:** `python-architecture-guide`,
  `python-tooling-guide` (swap in `python-testing-guide` for contract or integration
  harnesses)
- **Feature, bugfix, or refactor:** `python-style-guide` (add
  `python-architecture-guide` when changing Layer 0 boundaries or CLI contracts)
- **Schema or boundary hardening:** `python-architecture-guide`, `python-style-guide`
  (or `python-testing-guide`, `python-style-guide` for test coverage)
- **Tests and fixtures:** `python-testing-guide` (add `python-style-guide` or
  `python-tooling-guide`)
- **Tooling, packaging, or gates:** `python-tooling-guide` (add `python-style-guide`
  when remediating lint or type findings)

For multi-slice planning and contract pinning, see
`python-domain-planning -> #quick-workflow-routing` and
`python-domain-planning -> reference/workflow-routes.md`. Offload criteria and runtime
escalation (Python vs. Bun/TypeScript vs. Bash) belong to `skill-architect`.

## Inputs And Blocked Conditions

Infer create, edit, or test-only work from the request and repository state. Establish
the target CLI or `src/lib/` package, requested behavior and frozen contracts, and I/O
or dependency needs. Return `BLOCKED:` only for genuinely missing inputs or conflicts:

- `BLOCKED: Missing target identity — specify the CLI or library under scripts/python/.`
- `BLOCKED: Missing requested behavior — specify the behavior or test change required.`
- `BLOCKED: Target <name> not found under scripts/python/ for edit or test work.`
- `BLOCKED: New third-party dependency <pkg> requires explicit authorization.`

## Procedure

1. **Audit existing capabilities and frozen contracts.** Inspect
   `scripts/python/pyproject.toml`, `ruff.toml`, `pyrightconfig.json`, `src/cli/runtime.py`,
   and existing `src/lib/` packages. Reuse `lib.fs`, `lib.markdown`, and `lib.json_schema`
   instead of duplicating primitives; preserve unrelated flags, stdout shapes, exit codes,
   and packaged schema paths.
2. **Design cohesive capability packages and thin adapters.** Keep domain logic in
   acyclic `src/lib/<capability>/` packages with explicit PEP 484 `__init__.py` facades
   (no `shared/` grab-bag). Consult
   [Architecture And Libraries](reference/architecture-and-libraries.md) and
   [CLI Contract](reference/cli-contract.md).
3. **Implement pure `src/lib/` modules and thin Click adapters.** Validate inputs at
   boundaries, keep `src/lib/` free of `click`, `SystemExit`, and `print()`, and route
   CLI exit codes, JSON encoding, and `OutputFormat` through `src/cli/runtime.py`.
4. **Reconcile `pyproject.toml` registration.** Register every CLI under
   `[project.scripts]` as `<kebab-name> = "cli.<snake_name>:main"` and run
   `uv sync --directory scripts/python`. Keep `packages = ["src/cli", "src/lib"]` fixed.
5. **Write layered tests at 100% unit branch coverage.** Organize suites under
   `tests/{unit,integration,contract,fakes,helpers}/` with one classification marker per
   test. Consult [Testing And Coverage](reference/testing-and-coverage.md).
6. **Run the verification ladder.** Execute from the repository root (or run
   `make check-python` plus `--help` for touched CLIs):
   - `uv run --directory scripts/python ruff format --check src tests`
   - `uv run --directory scripts/python ruff check src tests`
   - `uv run --directory scripts/python pyright`
   - `uv run --directory scripts/python pytest --no-cov <affected-test-files>`
   - Unit branch coverage gate: run the exact `COVERAGE_FILE=.coverage.unit` command in
     [Testing And Coverage](reference/testing-and-coverage.md)
   - `uv run --directory scripts/python pytest -q`
   - `uv run --directory scripts/python <script-name> --help` (exits `0`)

## Gotchas

- **Zero `src/lib/shared/` grab-bag:** Place domain-neutral primitives in Layer 0 module
  `lib.errors` or packages (`lib.fs`, `lib.markdown`, `lib.json_schema`);
  `tests/contract/test_architecture_boundaries.py` enforces banned names and Layer 0–4
  rules, while `ruff.toml` (`TID251`) additionally bans `lib.shared`.
- **Use `--directory scripts/python` for pytest:** Passing `--project scripts/python`
  from the repo root can collect unrelated tests outside `scripts/python/`.
- **Single test marker enforced:** `tests/conftest.py` fails collection if any test
  lacks exactly one of `unit`, `integration`, or `contract`.
- **Focused runs need `--no-cov`:** Default `addopts` enforces a repo-wide 100% floor.
- **Keep `--import-mode=importlib` after `-o addopts=`:** Clearing `addopts` drops the
  configured import mode unless passed explicitly (matching root `Makefile`).

## Expected Output

Return the canonical worker result envelope (`schemas/worker-result.schema.json`) with a
concise `## Deliverable` listing edited `scripts/python/` paths, `pyproject.toml` or
CLI contract changes, and exact verification commands with observed results.

## References

- [Architecture And Libraries](reference/architecture-and-libraries.md) — Workspace
  `src/{lib,cli}` tree, acyclic Layer 0–4 boundaries, deterministic invariants, and
  1-hop Python guide pointers.
- [CLI Contract](reference/cli-contract.md) — Thin Click adapter rules, `cli.runtime`
  exports, stdout/stderr purity, exit codes, and a compact idiomatic example.
- [Testing And Coverage](reference/testing-and-coverage.md) — `conftest.py` marker
  enforcement, Click 8.2+ stream separation, and the 100% unit branch coverage command.
