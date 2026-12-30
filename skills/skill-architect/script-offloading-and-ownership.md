# Script Offloading And Ownership

Use deterministic scripts to remove LLM drift, improve verification quality, and cut
token burn whenever a skill or workflow contains repeatable, well-understood mechanical
work.

## Why Offload Deterministic Work

Asking an agent to re-read dozens of files, enforce syntax invariants, or format exact
structured outputs in prose wastes context window and fails silently on edge cases. A
small, tested CLI script turns probabilistic compliance into a single reproducible call
with exact exit codes and compact stdout.

### Offload To A Script When Two Or More Hold

- **Exactness and zero-drift invariants:** Frontmatter or JSON Schema validation, AST or
  Markdown linting, path-containment and symlink checks, link/anchor resolution, stable
  ID/slug generation, or canonical serialization.
- **Repetition or fan-out:** Scanning all skills, batch-transforming files, extracting
  metadata across directories, or running a gate after every edit.
- **Token compression:** The script reads many files or large payloads and emits only
  compact JSON or failing diagnostics so the agent never burns context on raw noise.
- **Crisp, stable I/O contract:** Well-defined inputs (paths, flags, stdin JSON) map to
  deterministic stdout and explicit exit codes without semantic ambiguity.

### Keep In LLM Prose When

- **Judgment or ambiguity dominates:** Weighing design trade-offs, reviewing prose
  effectiveness, diagnosing novel root causes, or synthesizing conflicting evidence.
- **The task is a genuine one-off:** A single ad-hoc migration or inspection that will
  not recur belongs in a one-shot command (`generic-executor`), not a permanently
  maintained registered script and test suite.
- **Heuristics are still shifting:** Wait until the rule is stable enough to assert in a
  test before encoding it in code.

### The Hybrid Pattern (Preferred For Complex Gates)

Split reviews and pipelines into a **deterministic script front-end** plus a **focused
LLM judgment pass**:

- `check-skill` enforces mechanical rules (`FM-001` through `TABLE-001`, with `ROUTE-001`
  warning-only unless listed in `REQUIRE`) deterministically in milliseconds so
  `skill-reviewer` spends its full context window on disclosure judgment, trigger
  discrimination, and instruction clarity.
- `plan-audit` catches structural, manifest, schema, DAG, and traceability defects before
  the auditor evaluates architectural soundness.
- `init-task-packet` and `validate-task-structure` enforce packet schemas atomically so
  `breakdown-tasks` focuses on slicing quality.

## Strict Runtime Escalation Ladder

Choose the lowest-risk runtime that satisfies the job.

1. **Python (`skill-script-python-writer`) — Default runtime.**
   Use Python first for YAML, JSON, TOML, JSON Schema, filesystem traversal, atomic state
   files, text/regex transforms, and orchestrating external CLIs (`subprocess.run` with
   argv lists is safer, easier to quote, and easier to test than shell pipelines).
2. **Bun/TypeScript (`skill-script-node-writer`) — Ecosystem-only.**
   Use Bun/TypeScript *only* when core logic depends on an npm/JS ecosystem library
   without a clean Python equivalent (such as `remark`/`mdast`/`unist`, the TypeScript
   compiler API, or JS/TS AST parsers). Never choose Bun/TypeScript for general JSON, file,
   or CLI automation.
3. **Bash (`skill-script-bash-writer`) — Last resort only.**
   Use Bash *only* when Python and Bun/TypeScript genuinely cannot fit — thin `Makefile`
   or shell-hook glue, or bare-shell environment probes where `uv`/Python cannot be
   assumed present. Calling `git`, `jq`, or `shellcheck` is not by itself a reason to
   write Bash; wrap them in Python unless bare-shell execution is required. Maintain
   macOS Bash 3.2 compatibility.

## Centralized-Only Placement And Centralized-Library Architecture

### Centralized Package Roots Only (No Stray Scripts)

All executable helper scripts must live exclusively in one of the three centralized
runtime workspaces:

- `scripts/python/` (`uv` + hatchling package)
- `scripts/node/` (Bun/TypeScript workspace)
- `scripts/shell/` (thin `Makefile`-driven Bash 3.2 workspace)

**Forbidden:** Do not place executable `.py`, `.ts`, `.js`, `.mjs`, `.cjs`, `.sh`,
`.bash`, or `.bats` files inside `skills/<name>/`, `skills/<name>/scripts/`, `agents/`,
or ad-hoc repo directories. Centralization keeps dependency locks, shared internal
libraries, typecheckers, linters, and 100% unit-coverage gates unified in one place.
Non-executable starter templates inside a skill, if needed, must use a `.tmpl` suffix.

### Expansive `src/lib/` + Thin `src/cli/` (Python And Bun/TypeScript)

Python and Bun/TypeScript workspaces are engineered as extensible packages with a strict
`src/{lib,cli}` split:

- **`src/cli/` — One thin adapter file per CLI:** Parses arguments, calls library
  capabilities, emits pure stdout and `Error:` stderr, and maps domain exceptions to exit
  codes. Always registered in `pyproject.toml` `[project.scripts]` or `package.json`
  `"scripts"`. Target ≤ 80–120 lines; zero business logic.
- **`src/lib/` — Expansive, cohesive capability layer:** Organized by reusable
  domain and technical capabilities (`src/lib/<capability>/__init__.py` with explicit
  `__all__` in Python; `src/lib/<capability>/index.ts` with explicit named re-exports in
  Bun/TypeScript). In Python, give cross-cutting primitives named foundational packages
  (`lib.fs`, `lib.markdown`, `lib.json_schema`) instead of a catch-all `shared/`
  grab-bag; in Bun/TypeScript, keep `src/lib/shared/` strictly minimal. Do not mirror CLI
  names 1:1 into isolated per-CLI silos — extend or compose existing `src/lib/`
  capabilities first so multiple CLIs share one tested source of truth.
- **Small-file hygiene (no monoliths):** Keep capability and shared modules focused and
  single-responsibility (~50–250 lines per file). Treat ~300 lines as a split trigger so
  modules stay well below monolith size. Split test files to mirror capability submodules
  rather than dumping everything into one oversized test file.

### Thin Shell Model (`scripts/shell/`)

Keep `scripts/shell/` intentionally thin: small executable entry points (`src/<name>.sh`,
target ≤ 150 lines) invoked through `scripts/shell/Makefile`, backed by a single minimal
utility library (`lib/shared/common.sh`) for universal primitives (exit codes, logging,
`require` dependency checks, cleanup registration). Do not build a sprawling Bash library
hierarchy — if a task needs multi-file libraries or rich parsing, escalate to Python.

## Ownership, Language Delegation, And Slicing Rules

- **Single owner per script (libraries + CLI + 100% unit tests together):** Each
  `skill-script-<runtime>-writer` owns creating, editing, refactoring, testing, and
  verifying scripts under its runtime root. Do not split "write script" and "write tests"
  into separate tasks.
- **Script + skill changes slice cleanly into two ordered tasks:**
  1. Build or update the deterministic script and pass its runtime typecheck, lint, and
     100% unit-coverage gate via `skill-script-<runtime>-writer`.
  2. Wire or update the consuming skill via `skill-factory` and verify with
     `make check-skill`.
- **Offload and escalation authority:** `skill-architect` retains ownership of
  script-offloading criteria, centralized-only placement under `scripts/{python,node,shell}/`,
  and the Python → Bun/TypeScript → Bash runtime escalation ladder. Once Python is selected,
  `python-domain-planning` owns vertical slicing, contract pinning, and slice-to-guide
  routing.
- **Passive language-domain delegation:** `skill-script-python-writer` is the
  centralized-script operational branch of the Python skill family (paired with
  `enterprise-python-writer` for user projects) and owns only OpenCode's `scripts/python/`
  workspace contracts. Route each Python script slice to **1–2 passive Python guides**
  (`python-style-guide`, `python-architecture-guide`, `python-tooling-guide`,
  `python-testing-guide`) via `python-domain-planning -> #quick-workflow-routing` and
  `python-domain-planning -> reference/workflow-routes.md` rather than attaching all four
  at once. `skill-script-node-writer` defers general TypeScript/Bun conventions to
  `typescript-style-guide`, `typescript-tooling-guide`, and `typescript-testing-guide`
  and owns only OpenCode's centralized `scripts/node/` workspace contracts. Keep attached
  references within the standard 0–3 documentation budget.
- **Hard boundary vs. user codebases:** `skill-script-*-writer` owns only OpenCode's
  centralized automation under `scripts/{python,node,shell}/`. External user projects
  belong to `enterprise-python-writer`, `enterprise-typescript-writer`,
  `enterprise-java-writer`, `enterprise-kotlin-writer`, `android-kotlin-writer`,
  `enterprise-go-writer`, `cloud-native-go-writer`, or `generic-executor` — never carry
  repo-script workspace contracts into external codebases.

## Verification Evidence Required To Close Script Tasks

All three runtimes require **100% unit test coverage** plus clean lint/type checks across
both source and tests. Run the canonical root `Makefile` target for the affected runtime
(or `make check-scripts` for all three) plus the registered CLI `--help`:

- **Python (`scripts/python/`):** `make check-python` — runs
  `uv run --directory scripts/python ruff format --check src tests`,
  `uv run --directory scripts/python ruff check src tests`,
  `uv run --directory scripts/python pyright`, strict **100% unit branch coverage**
  (`COVERAGE_FILE=.coverage.unit uv run --directory scripts/python pytest -c pyproject.toml -o addopts= --import-mode=importlib tests -m unit --cov=cli --cov=lib --cov-config=pyproject.toml --cov-report=term-missing --cov-fail-under=100 -q`),
  and full `uv run --directory scripts/python pytest -q`. Verify registered CLI `--help`;
  see `skill-script-python-writer` for runtime specifics.
- **Bun/TypeScript (`scripts/node/`):** `make check-node` — runs
  `bun run --cwd scripts/node typecheck`, `bun run --cwd scripts/node lint`, strict
  **100% unit coverage** (`bun run --cwd scripts/node test:unit:coverage`), and full
  `bun run --cwd scripts/node test`. Verify registered CLI `--help`; see
  `skill-script-node-writer` for runtime specifics.
- **Bash (`scripts/shell/`):** `make check-shell` (delegates to
  `make -C scripts/shell check`) — runs `shellcheck`, `shfmt -d`, `bats` over unified
  `tests/`, and **100% `bashcov` line coverage**. Verify CLI `--help`; see
  `skill-script-bash-writer` for runtime specifics.
