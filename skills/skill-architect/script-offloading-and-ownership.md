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

- `check-skill` enforces 9 mechanical rules (`FM-001` through `TABLE-001`) deterministically
  in milliseconds so `skill-reviewer` spends its full context window on disclosure
  judgment, trigger discrimination, and instruction clarity.
- `plan_audit.py` catches structural, schema, and traceability defects before the auditor
  evaluates architectural soundness.
- `init-task-packet` and `validate-task-structure` enforce packet schemas atomically so
  `breakdown-tasks` focuses on slicing quality.

## Strict Runtime Escalation Ladder

Choose the lowest-risk runtime that satisfies the job. Do not pick a weaker runtime out
of habit.

1. **Python (`skill-script-python-writer`) — Default for ~90% of scripts.**
   Use Python first for YAML, JSON, TOML, JSON Schema, filesystem traversal, atomic state
   files, text/regex transforms, and orchestrating external CLIs (`subprocess.run` with
   argv lists is safer, easier to quote, and easier to test than shell pipelines).
2. **Node / TypeScript / Bun (`skill-script-node-writer`) — Ecosystem-only.**
   Use Node *only* when core logic depends on an npm/JS ecosystem library without a clean
   Python equivalent (such as `remark`/`mdast`/`unist`, the TypeScript compiler API, or
   JS/TS AST parsers). Never choose Node for general JSON, file, or CLI automation.
3. **Bash (`skill-script-bash-writer`) — Last resort only.**
   Use Bash *only* when Python and Node genuinely cannot fit — for example, thin
   `Makefile` or shell-hook glue, or bare-shell environment probes where Python/`uv`
   cannot be assumed present. Calling `git`, `jq`, or `shellcheck` is not by itself a
   reason to write Bash; wrap them in Python unless bare-shell execution is required.
   When Bash is unavoidable, maintain macOS Bash 3.2 compatibility.

## Ownership And Slicing Rules

- **Single owner per script (implementation + tests together):** Each
  `skill-script-<runtime>-writer` owns creating, editing, refactoring, testing, and
  verifying scripts under its runtime root (`scripts/python/`, `scripts/node/`, or
  `scripts/shell/`). Do not split "write script" and "write tests" into separate tasks;
  keep the script, its tests, and its registration in one cohesive task.
- **Script + skill changes slice cleanly into two ordered tasks:**
  1. Build or update the deterministic script and pass its runtime test/lint/typecheck
     gate via `skill-script-<runtime>-writer` (locks CLI flags, JSON schema, exit codes).
  2. Wire or update the consuming skill via `skill-factory` and verify with
     `make check-skill`.
- **Self-contained writer references:** Each script writer owns its own runtime
  conventions under local `reference/` files, so ordinary worker packets need only the
  single writer operation (zero extra conventions skill load).
- **Hard boundary vs. user codebases:** `skill-script-*-writer` owns only OpenCode's
  deterministic automation under `scripts/{python,node,shell}/`. External user projects
  belong to `python-project-*`, `node-project-*`, or `generic-executor`; never carry
  repo-script conventions (Click, cleye, Bun, `conftest.py` markers, `Makefile` targets)
  into external codebases.

## Verification Evidence Required To Close Script Tasks

- **Python (`scripts/python/`):** `uv run --directory scripts/python ruff format --check`,
  `ruff check`, `pyright`, strict 100% unit gate (`COVERAGE_FILE=.coverage.unit ...`),
  full `pytest -q`, and registered CLI `--help`.
- **Node (`scripts/node/`):** `bun run --cwd scripts/node typecheck`, `lint`, `test`,
  `test:coverage` (inspect uncovered lines), and registered CLI `--help`.
- **Bash (`scripts/shell/`):** `make -C scripts/shell check` (`shellcheck`, `shfmt -d`,
  `bats`, 100% `bashcov` coverage) and CLI `--help`.
