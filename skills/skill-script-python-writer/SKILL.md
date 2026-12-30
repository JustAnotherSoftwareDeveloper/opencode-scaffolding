---
name: skill-script-python-writer
description: "Use when creating, editing, refactoring, or testing centralized Python helper scripts under scripts/python/, extending the Python skill family with OpenCode workspace contracts, cohesive src/lib/ packages, thin Click CLIs, and 100% unit branch coverage."
selection:
  role: owner
  tags:
    actions: [create Python script, edit Python script, refactor Python script, write Python script tests]
    inputs: [Python script requirements, existing scripts/python script]
    outputs: [cohesive Python capability library, thin Click CLI, 100% branch-covered pytest suite]
    topics: [OpenCode skill scripts, Python CLI automation, scripts/python]
    environments: [scripts/python, uv, pytest]
    constraints: [centralized scripts/python workspace, 100% unit branch coverage]
  use_when:
    - "a deterministic helper script or capability library under scripts/python/ must be created, edited, refactored, or tested"
  not_for:
    - "general user Python applications, libraries, or services outside scripts/python/ (use enterprise-python-writer)"
    - "scripts requiring Node/remark/TypeScript APIs (use skill-script-node-writer)"
class: operation
---

# Deterministic Python Script Implementation And Testing

Build, edit, refactor, or test deterministic Python helper scripts and capability
libraries under centralized `scripts/python/`. This skill extends the main Python skill
family with OpenCode's centralized script workspace contracts; one owner delivers the
`src/lib/` capability modules, thin `src/cli/` adapter, `pyproject.toml` registration,
and 100% unit branch coverage end-to-end.

All executable Python helper scripts live exclusively in centralized `scripts/python/` —
never place `.py` scripts inside `skills/<name>/` or ad-hoc repo folders.

## Inherited Python Skill Family

This skill stays intentionally thin and inherits all general Python engineering standards
from the four orthogonal passive guides in the Python skill family. Load the guide(s)
matching the slice via the `skill` tool rather than inventing local conventions:

- **`python-style-guide`:** Code-level craft — module facades (`__init__.py` + PEP 561
  `as` re-exports + `__all__`), frozen slotted dataclasses, Pydantic v2 edge validation,
  `StrEnum`/`NewType`/discriminated unions, typed domain exceptions with `from exc`,
  88-character Google-style docstrings (`D400`/`D401`/`D404`, no Sphinx reST markup),
  sparse why-only comments, code-level pytest craft, and anti-LLM-slop rules.
- **`python-architecture-guide`:** System architecture — cohesive `src/lib/<capability>/`
  packages, thin `src/cli/` adapters, Hexagonal `Protocol` seams + constructor DI,
  explicit composition root, stdout/stderr purity, `ExitCode(IntEnum)`, and OWASP/path
  safety.
- **`python-tooling-guide`:** Toolchain and packaging — `uv` lifecycle, standalone 88-char
  `ruff.toml` with the full enterprise ruleset, strict `pyright`, `hatchling` wheel
  packaging, `py.typed`, and clean-venv verification.
- **`python-testing-guide`:** Test architecture — `tests/{unit,integration,contract,fakes}/`
  layers, verified fakes over unowned-internal mocks, strict `pyproject.toml` pytest
  config (`--import-mode=importlib`, `strict_markers`, `strict_config`, `xfail_strict`,
  `filterwarnings = ["error"]`), and honest branch coverage (`branch = true`,
  `exclude_also`).

This skill owns only the workspace-specific deltas for `scripts/python/`.

## Inputs And Blocked Conditions

Infer create, edit, or test-only work from the request and repository state — do not
require a separate mode flag. Establish:

- **Target identity:** Kebab-case CLI entry point (e.g., `check-skill`) or existing
  capability package under `scripts/python/src/lib/` or `src/cli/`.
- **Requested behavior:** What the capability or CLI must compute, validate, transform,
  or test, plus any frozen CLI/JSON/exit-code or schema contracts that must remain stable.
- **I/O and dependencies:** Arguments, options, stdin/file inputs, stdout/stderr formats,
  exit codes, and any dependency beyond the current `scripts/python/pyproject.toml` set.

Return `BLOCKED:` only for genuinely missing required inputs or conflicts:

- `BLOCKED: Missing target identity — specify the CLI or library under scripts/python/.`
- `BLOCKED: Missing requested behavior — specify the behavior or test change required.`
- `BLOCKED: Target <name> not found under scripts/python/ for edit or test work.`
- `BLOCKED: New third-party dependency <pkg> requires explicit authorization.`

## Procedure

1. **Audit existing `src/lib/` capabilities and frozen contracts first.** Inspect
   `scripts/python/pyproject.toml`, `ruff.toml`, `pyrightconfig.json`, existing
   foundational and domain packages under `src/lib/`, `src/cli/`, and `tests/`. Reuse
   existing foundational packages (`lib.fs`, `lib.markdown`, `lib.json_schema`) and domain
   capabilities instead of duplicating parsers or creating per-CLI silos. Preserve all
   unrelated CLI flags, stdout payloads, exit codes, and packaged schema paths.
2. **Design cohesive capability packages without a `shared/` grab-bag.** Organize code
   into named foundational packages and cohesive domain packages under
   `src/lib/<capability>/` with explicit PEP 561 `__init__.py` facades (`__all__`),
   strict acyclic dependencies, and focused modules (~50–250 lines, split around ~300).
   Keep CLI transport concerns (`ExitCode`, error formatting, JSON serialization) in
   `src/cli/runtime.py` and one thin Click adapter per CLI in `src/cli/<snake_name>.py`
   (≤ 80–120 lines). Consult
   [Architecture And Libraries](reference/architecture-and-libraries.md) and
   [CLI Contract](reference/cli-contract.md).
3. **Implement strictly typed, pure library modules and thin CLI adapters.** Apply
   `python-style-guide` and `python-architecture-guide`: validate untrusted inputs at
   boundaries (Pydantic v2 or explicit schema checks), pass frozen slotted dataclasses
   and `StrEnum`s internally, keep `src/lib/` free of `click`, `SystemExit`, and
   `print()`, inject clocks/I/O via `Protocol` where needed, and resolve packaged assets
   via `importlib.resources` (or explicit root override).
4. **Reconcile `pyproject.toml` registration.** Register every CLI under
   `[project.scripts]` as `<kebab-name> = "cli.<snake_name>:main"` and run
   `uv sync --directory scripts/python`. `packages = ["src/cli", "src/lib"]` stays fixed
   so new `src/lib/<capability>/` packages require no build-table edits. Do not add
   unapproved third-party dependencies.
5. **Write layered unit (100% branch coverage), contract, and integration tests.** Organize
   tests under `tests/{unit,integration,contract,fakes,helpers}/` matching
   `python-testing-guide`. Give every test exactly one primary classification marker
   (`@pytest.mark.unit`, `@pytest.mark.integration`, or `@pytest.mark.contract`). Prefer
   real pure-core calls, `tmp_path`, and verified fakes over mocking `Path`/`os` or
   third-party internals. Consult
   [Testing And Coverage](reference/testing-and-coverage.md).
6. **Run the full verification ladder.** Execute from the repo root using `--directory`
   (or `make check-python`):
   - `uv run --directory scripts/python ruff format --check src tests`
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

- **No legacy `src/lib/shared/` grab-bag:** Promote cross-cutting technical primitives into
  named foundational capabilities (`lib.fs`, `lib.markdown`, `lib.json_schema`) and keep
  CLI transport (`ExitCode`, stderr formatting) in `src/cli/runtime.py`.
- **No Sphinx/reST markup in docstrings:** Follow `python-style-guide -> reference/docstrings-and-comments.md`
  strictly — 88-char Google docstrings (`D400`/`D401`/`D404`), plain names or single
  backticks, attribute-style `@property` phrasing, and sparse why-only comments.
- **Always use `--directory scripts/python` for pytest:** Running `uv run --project
  scripts/python pytest` from the repo root can collect unrelated tests outside
  `scripts/python/`.
- **Mandatory single test classification:** `scripts/python/tests/conftest.py` enforces
  that every test carries exactly one of `unit`, `integration`, or `contract`.
- **Pass `--no-cov` on focused pytest runs:** Default `addopts` enforces a repo-wide
  100% floor that fails single-file runs unless `--no-cov` is passed.
- **Strict Pyright checks both `src` and `tests`:** Annotate test helpers cleanly, use
  PEP 561 explicit `as` re-exports in every `src/lib/<capability>/__init__.py`, and never
  suppress diagnostics with unchecked `Any` or unnecessary `# type: ignore`.

## Expected Output

Return the canonical worker result envelope (`schemas/worker-result.schema.json`) with a
concise `## Deliverable` listing files created or edited under `scripts/python/`, any
`pyproject.toml` registration or CLI contract changes, and the exact verification
commands run with pass/fail results.

## References

- [Architecture And Libraries](reference/architecture-and-libraries.md) — Centralized
  `src/{lib,cli}` topology, layered zero-`shared/` capability boundaries, deterministic
  automation invariants, and workspace toolchain deltas.
- [CLI Contract](reference/cli-contract.md) — Thin Click 8.4 adapter rules, `cli.runtime`
  exit codes, stdout/stderr purity, and a compliant capability + CLI example.
- [Testing And Coverage](reference/testing-and-coverage.md) — `conftest.py` marker
  enforcement, layered `tests/` layout, Click 8.2+ `CliRunner` stream separation, and the
  100% unit branch coverage gate.
