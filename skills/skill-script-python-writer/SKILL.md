---
name: skill-script-python-writer
description: "Use when creating, editing, refactoring, or testing centralized Python helper scripts under scripts/python/, including expansive src/lib/ packages, thin Click CLIs, pyproject.toml registration, and 100% unit pytest coverage."
selection:
  role: owner
  tags:
    actions: [create Python script, edit Python script, write Python script tests]
    inputs: [Python script requirements, existing scripts/python script]
    outputs: [shared Python library, thin Click CLI, 100% unit pytest suite]
    topics: [OpenCode skill scripts, Python CLI automation]
    environments: [scripts/python, uv, pytest]
    constraints: [centralized scripts/python workspace, 100% unit coverage]
  use_when:
    - "a deterministic helper script or shared library under scripts/python/ must be created, edited, refactored, or tested"
  not_for:
    - "general user Python applications, libraries, or services outside scripts/python/"
    - "scripts requiring Node/remark/TypeScript APIs (use skill-script-node-writer)"
class: operation
---

# Deterministic Python Script Implementation And Testing

Build, edit, refactor, or test deterministic Python helper scripts and shared libraries
under centralized `scripts/python/`. This is the default runtime for OpenCode automation
scripts; one owner delivers the shared `src/lib/` capability modules, thin per-CLI
adapter under `src/cli/`, `pyproject.toml` registration, and 100% unit pytest coverage
end-to-end.

All executable Python helper scripts live exclusively in centralized `scripts/python/` —
never place `.py` scripts inside `skills/<name>/` or ad-hoc repo folders.

For general Python language conventions (naming, imports, docstrings, annotations,
control flow, and code-level test craft), load `python-style-guide`. For general Python
tooling, checker, or test-suite mechanics, load `python-tooling-guide` or
`python-testing-guide`. This skill owns only `scripts/python/` architecture,
shared-library boundaries, Click CLI contracts, automation safety, and verification gates.

## Inputs And Blocked Conditions

Infer create, edit, or test-only work from the request and repository state — do not
require a separate mode flag. Establish:

- **Target identity:** Kebab-case CLI entry point (e.g., `check-skill`) or existing
  capability package/module under `scripts/python/src/lib/` or `src/cli/`.
- **Requested behavior:** What the capability or CLI must compute, validate, transform,
  or test, plus any CLI/JSON/exit-code contracts that must stay compatible.
- **I/O and dependencies:** Arguments, options, stdin/file inputs, stdout/stderr formats,
  exit codes, and any required packages beyond the current `pyproject.toml` set.

Return `BLOCKED:` only for genuinely missing required inputs or conflicts:

- `BLOCKED: Missing target identity — specify the CLI or library under scripts/python/.`
- `BLOCKED: Missing requested behavior — specify the behavior or test change required.`
- `BLOCKED: Target <name> not found under scripts/python/ for edit or test work.`
- `BLOCKED: New third-party dependency <pkg> requires explicit authorization.`

## Procedure

1. **Audit existing `src/lib/` capabilities before writing new code.** Inspect
   `scripts/python/pyproject.toml`, existing capability packages under `src/lib/`,
   workspace primitives in `src/lib/shared/`, `src/cli/`, and `tests/`. Extend or compose
   existing shared library capabilities instead of duplicating logic or creating isolated
   per-CLI silos. Preserve unrelated behavior and public CLI flags on edits.
2. **Design the shared-by-default library surface and thin CLI contract.** Place reusable
   domain logic in an expansive capability package (`src/lib/<capability>/__init__.py`
   with explicit `__all__` backed by small focused submodules, target ~50–250 lines per
   file, split around ~300 lines) and cross-capability primitives in `src/lib/shared/`.
   Keep one thin Click adapter file per CLI in `src/cli/<snake_name>.py` (target ≤ 80–120
   lines, zero business logic). Consult
   [Architecture And Libraries](reference/architecture-and-libraries.md) and
   [CLI Contract](reference/cli-contract.md).
3. **Implement small, pure, typed library modules and the thin CLI adapter.** Keep
   `src/lib/` free of `click.echo()` and `SystemExit`; raise typed domain exceptions and
   resolve repo assets via `Path(__file__)` rather than hardcoded home paths. Translate
   exceptions into stderr `Error:` diagnostics and exit codes (`0/1/2/3`) in `src/cli/`.
   Wrap external commands with `subprocess.run(argv_list, ...)` rather than `shell=True`.
4. **Reconcile `pyproject.toml` registration.** Register every CLI under
   `[project.scripts]` as `<kebab-name> = "cli.<snake_name>:main"` (no unregistered
   production CLIs) and run `uv sync --project scripts/python`. `packages = ["src/cli",
   "src/lib"]` stays fixed so new `src/lib/<capability>/` packages need no build-table
   edits. Do not add unapproved third-party dependencies.
5. **Write classified unit (100% coverage) and integration tests.** Split test files to
   mirror capability submodules (`tests/test_<capability>_*.py`) plus CLI integration
   tests (`tests/test_<cli>_cli.py`). Give every test exactly one of `@pytest.mark.unit`
   or `@pytest.mark.integration`. Assert real observable behavior — never stub away the
   unit under test just to tick line coverage. Consult
   [Testing And Coverage](reference/testing-and-coverage.md).
6. **Run the full verification ladder.** Execute from the repo root using `--directory`
   (or inside `scripts/python/`):
   - `uv run --directory scripts/python ruff format --check src tests` (format first with
     `ruff format` if needed)
   - `uv run --directory scripts/python ruff check src tests`
   - `uv run --directory scripts/python pyright`
   - `uv run --directory scripts/python pytest --no-cov <affected-test-files>`
   - `COVERAGE_FILE=.coverage.unit uv run --directory scripts/python pytest -c pyproject.toml -o addopts= tests -m unit --cov=cli --cov=lib --cov-config=pyproject.toml --cov-report=term-missing --cov-fail-under=100`
   - `uv run --directory scripts/python pytest -q`
   - `uv run --directory scripts/python <script-name> --help` (for every touched CLI;
     exits `0`)
   Fix failures within scope. Report `PARTIAL` only if an external environment blocker or
   pre-existing unrelated failure prevents a clean pass.

## Gotchas

- **Do not mirror CLIs 1:1 into `src/lib/` silos:** Check existing `src/lib/` capability
  packages first and import through their `__init__.py` public surface.
- **No monolith files:** Split capability modules around ~300 lines into cohesive
  single-responsibility files (`models.py`, `parser.py`, `validate.py`, `render.py`);
  never ship 500–1,000+ line script files.
- **Always use `--directory scripts/python` for pytest:** Running `uv run --project
  scripts/python pytest` from the repo root collects broken legacy tests under `archive/`.
- **Mandatory single test marker:** `scripts/python/tests/conftest.py` rejects any test
  missing `@pytest.mark.unit` / `@pytest.mark.integration` or carrying both.
- **Pass `--no-cov` on focused pytest runs:** Default `addopts` enforces a repo-wide
  floor that fails single-file runs unless `--no-cov` is passed.
- **Formatting is not linting, and Pyright checks tests too:** Run `ruff check src tests`
  after `ruff format`, and annotate test helpers cleanly for `pyright` (`standard` mode
  over both `src` and `tests`).

## Expected Output

Return the canonical worker result envelope (`schemas/worker-result.schema.json`) with a
concise `## Deliverable` listing files created or edited under `scripts/python/`, any
`pyproject.toml` registration or CLI contract changes, and the exact verification
commands run with pass/fail results.

## References

- [Architecture And Libraries](reference/architecture-and-libraries.md) — Centralized
  `src/{lib,cli}` layout, shared-by-default capability packages (`__init__.py` +
  `__all__`), small-file hygiene bounds, automation-safety patterns, and `uv`/Ruff/Pyright
  contracts.
- [CLI Contract](reference/cli-contract.md) — Thin Click 8.2+/8.4 adapter rules, stdout
  purity, exit codes, unit-testable CLI wiring, and a verified multi-file capability
  example.
- [Testing And Coverage](reference/testing-and-coverage.md) — `conftest.py` markers,
  Click 8.2+ `CliRunner` stderr separation, clean 100% unit-coverage policy, anti-gaming
  rules, and verified unit + integration test examples.
