---
name: skill-script-bash-writer
description: "Use only as a last resort when creating, editing, or testing macOS Bash 3.2-compatible helper scripts under scripts/shell/ that cannot cleanly use Python or Node."
selection:
  role: owner
  tags:
    actions: [create Bash script, edit Bash script, write Bats tests]
    inputs: [last-resort Bash requirements, existing scripts/shell script]
    outputs: [Bash 3.2 script, Bats test suite, Makefile registration]
    topics: [OpenCode skill scripts, last-resort Bash automation]
    environments: [scripts/shell, Bash 3.2, Bats, Make]
    constraints: [last resort after Python and Node, macOS Bash 3.2 compatibility]
  use_when:
    - "an existing scripts/shell/ script must be edited or tested, or a new script cannot use Python or Node"
  not_for:
    - "general helper scripts where Python subprocess.run or stdlib works (use skill-script-python-writer)"
    - "scripts needing npm, remark, or TypeScript libraries (use skill-script-node-writer)"
class: operation
---

# Last-Resort Bash Script Implementation And Testing

Create, edit, refactor, or expand Bats test coverage for Bash helper scripts under
`scripts/shell/`. **Bash is a last-resort runtime:** use it only when editing an
existing `scripts/shell/` script or when Python (`skill-script-python-writer`) and Node
(`skill-script-node-writer`) genuinely cannot fit — such as thin `Makefile`/shell-hook
glue or bare-shell environment probes where `uv`/Python cannot be assumed available.
All scripts under `scripts/shell/` must maintain **macOS Bash 3.2 compatibility**.

## Inputs And Blocked Conditions

Infer create, edit, or test-only work from the request and repository state. Establish:

- **Script identity:** Kebab-case name (e.g., `tool-versions`) or existing path under
  `scripts/shell/src/` or `scripts/shell/lib/`.
- **Last-resort justification (for new scripts):** Why Python cannot cleanly perform
  the job (calling `git`, `jq`, or `shellcheck` alone does not justify Bash).
- **Requested behavior and I/O contract:** Options, positional arguments, stdin/file
  inputs, stdout format (JSON preferred), stderr behavior, exit codes, and external
  system tools required.

Return `BLOCKED:` only for genuinely missing required inputs or environment conflicts:

- `BLOCKED: Missing script identity — specify the target script under scripts/shell/.`
- `BLOCKED: Missing requested behavior — specify the behavior or test change required.`
- `BLOCKED: Target script <name> not found under scripts/shell/ for edit or test work.`
- `BLOCKED: Required shell tooling missing — run make -C scripts/shell deps-check.`

## Procedure

1. **Confirm last-resort fit and inspect the baseline.** For a new script, verify that
   Python (`subprocess.run` + stdlib) or Node cannot solve the problem more safely; if
   Python fits, stop and route to `skill-script-python-writer`. Otherwise read
   `scripts/shell/Makefile`, `lib/shared/common.sh`, `lib/shared/io.sh`,
   `tests/setup.bash`, and any existing files for the target script.
2. **Design a Bash 3.2-safe contract and layout.** Keep `src/<name>.sh` thin with
   `#!/usr/bin/env bash` and `set -euo pipefail`, sourcing `../lib/shared/common.sh`.
   Place non-trivial reusable functions in `lib/<name>/core.sh` (skip `lib/<name>/` for
   tiny single-purpose scripts). Consult
   [Workspace And Makefile](reference/workspace-and-makefile.md) and
   [Bash Patterns And CLI](reference/bash-patterns-and-cli.md); start from
   [cli-template.sh](templates/cli-template.sh) and
   [lib-template.sh](templates/lib-template.sh) for new scripts.
3. **Implement strict-mode, macOS Bash 3.2-compatible code.** Avoid Bash 4+ features
   (`declare -A`, `mapfile`/`readarray`, `[[ -v var ]]`, `${var,,}`), split
   `local`/`readonly` declarations from `$(...)` (`SC2155`), guard empty arrays with
   `${arr[@]+"${arr[@]}"}`, use `jq -n --arg` for safe JSON (or `io.sh`'s `write_json`
   for flat strings only), and pass `--` before user paths.
4. **Update `scripts/shell/Makefile` when adding a new entry point.** Add
   `run-<name>` to `.PHONY`, add a matching `help` line, and define `run-<name>` calling
   `bash "$(SCRIPT_DIR)src/<name>.sh"`. Do not modify unrelated targets.
5. **Write or update Bats tests.** Add or update `tests/<name>.bats` using
   `load 'setup'` (from `scripts/shell/tests/setup.bash`) and starting from
   [bats-template.bats](templates/bats-template.bats). Cover `--help`, success paths,
   `getopts` error paths, missing files, and edge cases; source `lib/<name>/core.sh`
   directly when unit-testing library branches. Consult
   [Bats And Coverage](reference/bats-and-coverage.md).
6. **Run full validation.** Execute from the repo root:
   - `make -C scripts/shell format` (if formatting updates are needed; `shfmt` uses tabs)
   - `make -C scripts/shell check` (runs `lint` with `shellcheck -x -S warning` +
     `validate-skill-meta`, `format-check`, `bats` tests, and 100% `bashcov` coverage)
   - `bash scripts/shell/src/<name>.sh --help` (for new scripts: usage on stdout,
     exit `0`, no `ERROR:` prefix; preserve exit `2` on stderr when editing legacy
     scripts like `tool-versions.sh`)
   Fix failures within scope. Report `PARTIAL` only on missing host tooling or
   pre-existing unrelated failures.

## Gotchas

- **macOS Bash 3.2 target:** No `declare -A`, `mapfile`/`readarray`, `[[ -v var ]]`,
  `**` globstar, or `${var,,}`; guard empty array expansions under `set -u` with
  `${arr[@]+"${arr[@]}"}`.
- **Do not re-declare `common.sh` constants or clobber its `EXIT` trap:**
  `lib/shared/common.sh` already declares `EXIT_SUCCESS`, `EXIT_RUNTIME`, `EXIT_USAGE`,
  and `EXIT_ENVIRONMENT` as `readonly` and registers `trap cleanup EXIT`. Use
  `register_cleanup` instead of installing a second `EXIT` trap.
- **Exact `common.sh` API:** `die`/`err` print `ERROR: ` (all caps), `info` prints
  `INFO: ` only when `${__verbose:-}` is non-empty (not `VERBOSE`), and `require`
  accepts command names only — never pass a message string as `$2`.
- **Silent `set -euo pipefail` traps:** Split `local x; x="$(cmd)"` (`SC2155`); never
  write `((count++))` when `count` can be `0` (exits `1` under `set -e`); remember
  `set -e` is silently disabled inside functions called in `if fn; then`.
- **`shfmt` and `bashcov`:** `shfmt` defaults to tab indentation, and `scripts/shell/Makefile` enforces **100% `bashcov` line coverage** across `test/*.bats` and `tests/*.bats`.

## Expected Output

Return the canonical worker result envelope (`schemas/worker-result.schema.json`) with a
concise `## Deliverable` listing files created or edited under `scripts/shell/`, any
`Makefile` target additions, and the exact verification commands and pass/fail results.

## References

- [Workspace And Makefile](reference/workspace-and-makefile.md) — Real `scripts/shell/`
  layout, resolver order, `Makefile` gates, and ground-truth `common.sh` / `io.sh` APIs.
- [Bash Patterns And CLI](reference/bash-patterns-and-cli.md) — Strict-mode traps,
  macOS Bash 3.2 & GNU/BSD portability, accurate ShellCheck policies, `getopts` CLI
  parsing, and safe JSON emission.
- [Bats And Coverage](reference/bats-and-coverage.md) — `tests/setup.bash`,
  `run --separate-stderr`, PATH mocks, sourcing `lib/` directly, and 100% `bashcov`
  coverage patterns.
- Starter templates: [cli-template.sh](templates/cli-template.sh),
  [lib-template.sh](templates/lib-template.sh), and
  [bats-template.bats](templates/bats-template.bats).
