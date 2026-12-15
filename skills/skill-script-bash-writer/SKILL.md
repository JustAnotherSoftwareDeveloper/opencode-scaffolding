---
name: skill-script-bash-writer
description: "Use only as a last resort when creating, editing, or testing thin, Makefile-driven, macOS Bash 3.2-compatible helper scripts under scripts/shell/ that cannot cleanly use Python or Bun/TypeScript."
selection:
  role: owner
  tags:
    actions: [create Bash script, edit Bash script, write Bats tests]
    inputs: [last-resort Bash requirements, existing scripts/shell script]
    outputs: [thin Bash 3.2 script, Bats test suite, Makefile target]
    topics: [OpenCode skill scripts, last-resort Bash automation]
    environments: [scripts/shell, Bash 3.2, Bats, Make]
    constraints: [last resort after Python and Node, macOS Bash 3.2 compatibility]
  use_when:
    - "an existing scripts/shell/ script must be edited or tested, or a new thin script cannot use Python or Bun/TypeScript"
  not_for:
    - "general helper scripts where Python subprocess.run or stdlib works (use skill-script-python-writer)"
    - "scripts needing npm, remark, or TypeScript libraries (use skill-script-node-writer)"
class: operation
---

# Thin Last-Resort Bash Script Implementation And Testing

Create, edit, or test thin, `Makefile`-driven Bash helper scripts under centralized
`scripts/shell/`. **Bash is a last-resort runtime:** use it only when editing an
existing `scripts/shell/` script or when Python (`skill-script-python-writer`) and
Bun/TypeScript (`skill-script-node-writer`) genuinely cannot fit — such as thin
`Makefile`/shell-hook glue or bare-shell environment probes where `uv`/Python cannot be
assumed available.

All executable shell scripts live exclusively under centralized `scripts/shell/` — never
place `.sh` or `.bats` files inside `skills/<name>/` or ad-hoc repo folders. Keep scripts
thin (target ≤ 150 lines) and maintain **macOS Bash 3.2 compatibility**.

## Inputs And Blocked Conditions

Infer create, edit, or test-only work from the request and repository state. Establish:

- **Script identity:** Kebab-case name (e.g., `tool-versions`) or existing path under
  `scripts/shell/src/`.
- **Last-resort justification (for new scripts):** Why Python cannot cleanly perform
  the job (calling `git`, `jq`, or `shellcheck` alone does not justify Bash).
- **Requested behavior and I/O contract:** Options, positional arguments, stdin/file
  inputs, stdout format (JSON preferred), stderr behavior, exit codes, and required
  external system commands.

Return `BLOCKED:` only for genuinely missing required inputs or environment conflicts:

- `BLOCKED: Missing script identity — specify the target script under scripts/shell/.`
- `BLOCKED: Missing requested behavior — specify the behavior or test change required.`
- `BLOCKED: Target script <name> not found under scripts/shell/ for edit or test work.`
- `BLOCKED: Required shell tooling missing — run make -C scripts/shell deps-check.`

## Procedure

1. **Confirm last-resort fit and inspect the baseline.** For a new script, verify that
   Python (`subprocess.run` + stdlib) or Bun/TypeScript cannot solve the problem more
   safely; if Python fits, stop and route to `skill-script-python-writer`. Otherwise read
   `scripts/shell/Makefile`, `lib/shared/common.sh`, `tests/setup.bash`, and any existing
   files for the target script.
2. **Design a thin, Bash 3.2-safe contract and layout.** Keep `src/<name>.sh` thin
   (target ≤ 150 lines) with `#!/usr/bin/env bash` and `set -euo pipefail`, sourcing
   `../lib/shared/common.sh` for universal primitives (exit codes, logging, `require`
   dependency checks, cleanup trap). Avoid building multi-file Bash libraries — if a
   script grows beyond a thin wrapper or needs complex parsing, escalate to Python.
   Consult [Workspace And Makefile](reference/workspace-and-makefile.md) and
   [Bash Patterns And CLI](reference/bash-patterns-and-cli.md); start from
   [cli.sh.tmpl](templates/cli.sh.tmpl) (and [lib.sh.tmpl](templates/lib.sh.tmpl) only
   when a small isolated helper genuinely improves testability).
3. **Implement strict-mode, macOS Bash 3.2-compatible code.** Avoid Bash 4+ features
   (`declare -A`, `mapfile`/`readarray`, `[[ -v var ]]`, `${var,,}`), split
   `local`/`readonly` declarations from `$(...)` (`SC2155`), guard empty arrays with
   `${arr[@]+"${arr[@]}"}`, use `jq -n --arg` for safe JSON, and pass `--` before user
   paths.
4. **Update `scripts/shell/Makefile` when adding a new entry point.** Add `run-<name>` to
   `.PHONY`, add a concise line under `help`, and define `run-<name>` invoking
   `@bash "$(SCRIPT_DIR)src/<name>.sh"`. Keep `scripts/shell/Makefile` strictly
   shell-only — do not add Python or Node targets here.
5. **Write or update Bats tests in unified `tests/`.** Add or update `tests/<name>.bats`
   using `load 'setup'` (from `scripts/shell/tests/setup.bash`) and starting from
   [bats.bats.tmpl](templates/bats.bats.tmpl). Cover `--help`, success paths, `getopts`
   error paths, missing dependencies via `PATH` mocks, and edge cases. Consult
   [Bats And Coverage](reference/bats-and-coverage.md).
6. **Run full validation.** Execute from the repo root:
   - `make -C scripts/shell format` (if formatting updates are needed; `shfmt` uses tabs)
   - `make -C scripts/shell check` (`shellcheck -x -S warning`, `shfmt -d`, `bats` over
     `tests/*.bats`, and **100% `bashcov` line coverage**)
   - `bash scripts/shell/src/<name>.sh --help` (usage on stdout, exit `0`, no `ERROR:`
     prefix)
   Fix failures within scope. Report `PARTIAL` only on missing host tooling or
   pre-existing unrelated failures.

## Gotchas

- **macOS Bash 3.2 target:** No `declare -A`, `mapfile`/`readarray`, `[[ -v var ]]`,
  `**` globstar, or `${var,,}`; guard empty arrays under `set -u` with
  `${arr[@]+"${arr[@]}"}`.
- **Keep it thin (≤ ~150 lines):** Do not build an expansive Bash library layer; if the
  problem needs shared domain packages or rich data processing, write Python instead.
- **Do not re-declare `common.sh` constants or clobber its `EXIT` trap:**
  `lib/shared/common.sh` already declares `EXIT_SUCCESS`, `EXIT_RUNTIME`, `EXIT_USAGE`,
  and `EXIT_ENVIRONMENT` as `readonly` and registers `trap cleanup EXIT`. Use
  `register_cleanup` with function names rather than installing a second `EXIT` trap.
- **Exact `common.sh` API:** `die`/`err` print `ERROR: ` (all caps), `info` prints
  `INFO: ` only when `${__verbose:-}` is non-empty (not `VERBOSE`), and `require`
  accepts command names only — never pass a message string as `$2`.
- **Silent `set -euo pipefail` traps:** Split `local x; x="$(cmd)"` (`SC2155`); never
  write `((count++))` when `count` can be `0` (exits `1` under `set -e`); remember
  `set -e` is silently disabled inside functions called in `if fn; then`.
- **`shfmt` and 100% `bashcov`:** `shfmt` defaults to tab indentation, and
  `scripts/shell/Makefile` enforces **100% `bashcov` line coverage** across
  `tests/*.bats`.

## Expected Output

Return the canonical worker result envelope (`schemas/worker-result.schema.json`) with a
concise `## Deliverable` listing files created or edited under `scripts/shell/`, any
`Makefile` target additions, and the exact verification commands and pass/fail results.

## References

- [Workspace And Makefile](reference/workspace-and-makefile.md) — Thin `scripts/shell/`
  layout, shell-only `Makefile` gates, and minimal `lib/shared/common.sh` API contract.
- [Bash Patterns And CLI](reference/bash-patterns-and-cli.md) — Strict-mode traps,
  macOS Bash 3.2 & GNU/BSD portability, ShellCheck rules, `getopts` CLI parsing, and
  safe JSON emission.
- [Bats And Coverage](reference/bats-and-coverage.md) — Unified `tests/setup.bash`,
  `run --separate-stderr`, PATH mocks, direct helper sourcing, and 100% `bashcov`
  coverage engineering.
- Non-executable starter templates: [cli.sh.tmpl](templates/cli.sh.tmpl),
  [lib.sh.tmpl](templates/lib.sh.tmpl), and [bats.bats.tmpl](templates/bats.bats.tmpl).
