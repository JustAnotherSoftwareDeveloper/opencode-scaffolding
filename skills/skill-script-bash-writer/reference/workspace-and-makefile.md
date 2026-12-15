# Workspace And Makefile

Thin `scripts/shell/` directory layout, shell-only `Makefile` targets and gates, and the
minimal `lib/shared/common.sh` shared utility contract.

## Thin Layout And Escalation Boundary

All executable shell helper scripts live exclusively under centralized `scripts/shell/`
(never inside `skills/<name>/`). Keep the workspace intentionally minimal:

```text
scripts/shell/
  Makefile                  # Entry points (run-<name>) and check gate (lint, format, test, 100% bashcov)
  src/
    <kebab-name>.sh         # Thin executable CLI entry point (chmod +x, set -euo pipefail, <= ~150 lines)
  lib/
    shared/
      common.sh             # Minimal universal utility lib (EXIT_*, die/err/info, require, register_cleanup)
    <kebab-name>/           # Optional small sourced helper ONLY when direct Bats unit testing genuinely needs it
      core.sh               # No set flags, no load-time side effects
  tests/
    setup.bash              # Unified Bats setup loading bats-{support,assert,file} and BATS_TEST_TMPDIR
    <kebab-name>.bats       # All Bats test suites live here
  fixtures/
    <kebab-name>/           # Read-only test fixtures referenced via $BATS_TEST_DIRNAME
  tmp/                      # Gitignored scratch directory
```

Do not build a sprawling Bash library tree or add shell JSON parsers. If a script
exceeds ~150 lines or needs reusable domain libraries, stop and escalate to
`skill-script-python-writer`.

## Shell-Only `Makefile` Targets And Gates

Invoke Makefile targets from the repo root with `make -C scripts/shell <target>`:

- **`deps-check`** — Checks `shellcheck`, `shfmt`, `bats`, `bashcov`, and Bats assertion
  helpers (`bats-assert`, `bats-support`, `bats-file`).
- **`lint`** — Runs `shellcheck -x -S warning` across `src/*.sh` and `lib/**/*.sh`. Keep
  this target strictly shell-only (cross-runtime Python or Node checks belong in the root
  `Makefile`).
- **`format` / `format-check`** — Runs `shfmt -w` / `shfmt -d` across `src/*.sh` and
  `lib/**/*.sh`. `shfmt` defaults to **tab indentation**.
- **`test`** — Runs `bats` across `tests/*.bats`.
- **`coverage`** — Runs `bashcov -- bats tests/*.bats` and **fails if line coverage is
  below 100%**.
- **`check`** — Default gate: `lint` + `format-check` + `test` + `coverage`.

When registering a new thin CLI script in `scripts/shell/Makefile`:

- Add `run-<name>` to `.PHONY`.
- Add a concise line under `help`.
- Add `run-<name>:` invoking `@bash "$(SCRIPT_DIR)src/<name>.sh"`.
- Do not add per-script `test-<name>` targets unless explicitly requested (`make -C
  scripts/shell test` already runs every `tests/*.bats` file).

## Minimal Shared Utility Library (`lib/shared/common.sh`)

`lib/shared/common.sh` is the single minimal shared library for universal utilities that
every thin shell script needs (especially dependency checking, consistent error handling,
and cleanup). Source it once from executable entry points in `src/` via `SCRIPT_DIR`:

```bash
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
readonly SCRIPT_DIR
# shellcheck source=../lib/shared/common.sh
source "${SCRIPT_DIR}/../lib/shared/common.sh"
```

Contract and exact exports:

- **Exit-code constants (already `readonly` — never re-declare them):**
  - `EXIT_SUCCESS=0`
  - `EXIT_RUNTIME=1`
  - `EXIT_USAGE=2`
  - `EXIT_ENVIRONMENT=3`
- **`die MESSAGE [EXIT_CODE]`** — Prints `ERROR: <MESSAGE>` to stderr and exits with
  `EXIT_CODE` (default `EXIT_RUNTIME=1`).
- **`err MESSAGE...`** — Prints `ERROR: <MESSAGE>` to stderr without exiting.
- **`info MESSAGE...`** — Prints `INFO: <MESSAGE>` to stderr only when `${__verbose:-}`
  is non-empty. (Set `__verbose=1` in `-v`/`--verbose` handlers; `VERBOSE=1` alone does
  not enable `info()`.)
- **`require COMMAND [COMMAND ...]`** — Verifies every required external command exists
  on `PATH`; exits with `EXIT_ENVIRONMENT` (`3`) on the first missing command. Pass
  command names only — never pass a help or error string as `$2`.
- **`register_cleanup TASK [TASK ...]` and `cleanup`** — `common.sh` automatically
  registers `trap cleanup EXIT` when sourced, running registered cleanup tasks in LIFO
  order.
  - *Quoting safety:* Because `cleanup()` evaluates registered entries on exit, never
    pass raw unquoted paths containing spaces or metacharacters. Register a dedicated
    cleanup function name (preferred):
    ```bash
    _cleanup_tmpdir() {
    	if [[ -n "${WORK_DIR:-}" && -d "${WORK_DIR}" ]]; then
    		rm -rf -- "${WORK_DIR}"
    	fi
    }
    register_cleanup _cleanup_tmpdir
    ```

Keep `lib/shared/` strictly limited to these universal primitives. Do not add custom
shell JSON serializers or general file frameworks to `lib/shared/`.
