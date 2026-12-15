---
name: skill-script-python-writer
description: "Use when creating, editing, refactoring, or testing deterministic Python helper scripts under scripts/python/, including Click CLIs, libraries, pyproject.toml registration, and pytest coverage."
selection:
  role: owner
  tags:
    actions: [create Python script, edit Python script, write Python script tests]
    inputs: [Python script requirements, existing scripts/python script]
    outputs: [deterministic Python script, pytest suite, pyproject registration]
    topics: [OpenCode skill scripts, Python CLI automation]
    environments: [scripts/python, uv, pytest]
    constraints: [deterministic automation, OpenCode scripts workspace]
  use_when:
    - "a deterministic helper script under scripts/python/ must be created, edited, refactored, or tested"
  not_for:
    - "general user Python applications, libraries, or services outside scripts/python/"
    - "scripts requiring Node/remark/TypeScript APIs (use skill-script-node-writer)"
class: operation
---

# Deterministic Python Script Implementation And Testing

Create, edit, refactor, or expand test coverage for deterministic Python helper scripts
under `scripts/python/`. This is the default runtime for OpenCode automation scripts;
one owner handles the CLI adapter, library modules, `pyproject.toml` registration, and
pytest verification end-to-end.

## Inputs And Blocked Conditions

Infer create, edit, or test-only work from the request and repository state — do not
require a separate mode flag. Establish:

- **Script identity:** Kebab-case entry-point name (e.g., `check-skill`) or existing
  path under `scripts/python/src/cli/` or `scripts/python/src/lib/`.
- **Requested behavior:** What the script must compute, validate, transform, or test,
  plus any CLI/JSON/exit-code contracts that must remain compatible.
- **I/O and dependencies:** Arguments, options, stdin/file inputs, stdout/stderr formats,
  exit codes, and any required packages beyond the existing `pyproject.toml` set.

Return `BLOCKED:` only for genuinely missing required inputs or conflicts:

- `BLOCKED: Missing script identity — specify the target script under scripts/python/.`
- `BLOCKED: Missing requested behavior — specify the behavior or test change required.`
- `BLOCKED: Target script <name> not found under scripts/python/ for edit or test work.`
- `BLOCKED: New third-party dependency <pkg> requires explicit authorization.`

## Procedure

1. **Inspect the baseline before changing files.** Check `scripts/python/pyproject.toml`,
   existing `src/cli/` and `src/lib/` modules, `src/lib/shared/`, and paired tests under
   `tests/`. Reuse or extend existing domain logic instead of duplicating it. For edits,
   preserve unrelated behavior and public CLI flags.
2. **Design the deterministic contract and placement.** Define exact inputs, stdout
   schema (JSON or explicit text/NUL stream), stderr `Error:` diagnostics, and exit
   codes (`0` ok, `1` runtime/validation failure, `2` usage/bad input, `3` environment
   error). Place reusable logic in a cohesive feature module or package under `src/lib/`
   and keep `src/cli/<snake_case>.py` as a thin Click adapter. Consult
   [Workspace And Design](reference/workspace-and-design.md) and
   [CLI And I/O Contract](reference/cli-and-io.md).
3. **Implement core logic and CLI adapter.** Write pure, typed, deterministically
   ordered functions in `src/lib/` that raise domain-specific exceptions rather than
   calling `sys.exit()`. Translate domain exceptions into stderr diagnostics and exit
   codes in `src/cli/`. Wrap any external command with `subprocess.run(argv_list, ...)`
   rather than `shell=True`.
4. **Reconcile `pyproject.toml` registration.** When adding or renaming a registered
   entry point, add `<kebab-name> = "cli.<snake_name>:main"` under `[project.scripts]`
   in `scripts/python/pyproject.toml` and run `uv sync --project scripts/python`. Do not
   modify unrelated entries or add unapproved dependencies.
5. **Write or update classified pytest coverage.** Add or update unit tests (direct
   calls to `lib.*` or `main.callback(...)` using `tmp_path` and `monkeypatch`) and
   integration tests (`CliRunner` or entry-point subprocess checks). Give every test
   exactly one of `@pytest.mark.unit` or `@pytest.mark.integration`. Consult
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
   - `uv run --directory scripts/python <script-name> --help` (for registered CLIs; exits 0)
   Fix failures within scope. Report `PARTIAL` only if an external environment blocker
   or pre-existing unrelated failure prevents a clean pass.

## Gotchas

- **Always use `--directory scripts/python` for pytest:** Running `uv run --project scripts/python pytest` from the repo root collects broken legacy tests under `archive/`.
- **Mandatory single test marker:** `scripts/python/tests/conftest.py` rejects any collected test missing `@pytest.mark.unit` / `@pytest.mark.integration` or carrying both.
- **Pass `--no-cov` on focused pytest runs:** `pyproject.toml`'s default `addopts` enforces an 85% repo-wide floor that fails single-file runs unless `--no-cov` is passed.
- **Formatting is not linting:** `ruff format` does not sort imports (`I`) and can leave 80-char `E501` lines intact — always run `ruff check` afterward.
- **Pyright checks tests too:** `pyrightconfig.json` includes both `src` and `tests` in `standard` mode; annotate test helpers and avoid untyped `dict` mismatches.

## Expected Output

Return the canonical worker result envelope (`schemas/worker-result.schema.json`) with a
concise `## Deliverable` listing files created or edited under `scripts/python/`, any
`pyproject.toml` registration or CLI contract changes, and the exact verification
commands run with pass/fail results.

## References

- [Workspace And Design](reference/workspace-and-design.md) — Directory layout, cohesive
  sizing, `src/lib/shared/` inventory, deterministic/atomic/path-safe patterns, and
  actual `pyproject.toml`/`ruff.toml`/`pyrightconfig.json` settings.
- [CLI And I/O Contract](reference/cli-and-io.md) — Click 8.4 patterns, stdout purity,
  exit codes, domain-exception translation, and a verified Ruff/Pyright-clean example.
- [Testing And Coverage](reference/testing-and-coverage.md) — `conftest.py` marker
  enforcement, Click 8.2+ `CliRunner` stderr separation, unit vs. integration testing,
  dual coverage gates, and real exclusion policy.
