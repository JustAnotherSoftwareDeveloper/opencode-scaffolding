# Workspace And Makefile

Ground-truth directory layout, resolver order, `Makefile` gates, and shared-library APIs
for `scripts/shell/`.

## Script-Root Resolution And Layout

The checked-in resolver selects the shell scripts root in this order:

1. Non-empty `OPENCODE_SCRIPTS_SHELL` environment variable.
2. Project-local `<project-root>/.opencode/scripts/shell` when that directory exists.
3. Global fallback `~/.config/opencode/scripts/shell`.

Directory layout:

```text
scripts/shell/
  Makefile                  # Entry points and check gate (lint, format-check, test, coverage)
  src/
    <kebab-name>.sh         # Executable CLI entry points (chmod +x, set -euo pipefail)
  lib/
    <kebab-name>/           # Optional per-script sourced library (only when non-trivial)
      core.sh               # No set flags, no load-time side effects
    shared/
      common.sh             # EXIT_* constants, die/err/info, require, register_cleanup
      io.sh                 # read_json_field, write_json, ensure_temp_dir
  tests/
    setup.bash              # Shared Bats setup loading /usr/lib/bats/* and BATS_TEST_TMPDIR
    <kebab-name>.bats       # All new Bats suites live here (legacy test/ also exists)
  fixtures/
    <kebab-name>/           # Read-only test fixtures referenced via $BATS_TEST_DIRNAME
  tmp/                      # Gitignored scratch directory
```

## `scripts/shell/Makefile` Targets And Gates

Invoke Makefile targets from the repo root with `make -C scripts/shell <target>`:

- **`deps-check`** — Checks `shellcheck`, `shfmt`, `bats`, `bashcov`, and system Bats
  helpers (`/usr/lib/bats/bats-{assert,support,file}`).
- **`lint`** — Runs `shellcheck -x -S warning` on `src/*.sh`, `lib/*.sh`, and
  `lib/*/*.sh`, then runs `validate-skill-meta`.
- **`format` / `format-check`** — Runs `shfmt -w` / `shfmt -d` on `src/*.sh`,
  `lib/*.sh`, and `lib/*/*.sh`. `shfmt` defaults to **tab indentation**.
- **`test`** — Runs `bats` over `test/*.bats` and `tests/*.bats`.
- **`coverage`** — Runs `bashcov -- bats test/*.bats tests/*.bats` and **fails if line
  coverage is below 100%**.
- **`check`** — Default gate: `lint` + `format-check` + `test` + `coverage`.

When registering a new CLI script in `scripts/shell/Makefile`:

- Add `run-<name>` to `.PHONY`.
- Add a concise line under the `help` target.
- Add `run-<name>:` invoking `@bash "$(SCRIPT_DIR)src/<name>.sh"`.
- Do not add per-script `test-<name>` targets unless explicitly requested (`make -C scripts/shell test` already runs all `tests/*.bats`).

## Ground-Truth `lib/shared/` API Reference

### `lib/shared/common.sh`

Source once from executable entry points in `src/` via `SCRIPT_DIR`:

```bash
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
readonly SCRIPT_DIR
# shellcheck source=../lib/shared/common.sh
source "${SCRIPT_DIR}/../lib/shared/common.sh"
```

Exact exports and behaviors:

- **Exit-code constants (already `readonly` — never re-declare them!):**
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
- **`require COMMAND [COMMAND ...]`** — Verifies every argument exists on `PATH`;
  exits with `EXIT_ENVIRONMENT` (`3`) on the first missing command. Pass command names
  only — never pass a help/error string as `$2`.
- **`register_cleanup TASK [TASK ...]` and `cleanup`** — `common.sh` automatically
  registers `trap cleanup EXIT` when sourced, running tasks in LIFO order.
  - *Security/quoting caveat:* `cleanup()` executes each task with `eval "$task"`.
    Never register raw unquoted paths containing spaces or metacharacters. Pass either a
    cleanup function name (preferred) or `printf '%q'`-escaped arguments:
    ```bash
    _cleanup_tmpdir() {
    	if [[ -n "${WORK_DIR:-}" && -d "${WORK_DIR}" ]]; then
    		rm -rf -- "${WORK_DIR}"
    	fi
    }
    register_cleanup _cleanup_tmpdir
    ```

### `lib/shared/io.sh`

Auto-sources `common.sh` if `die` is not yet defined. Exact exported names (note: **no
`io::` prefix**):

- **`read_json_field FIELD FILE`** — Extracts a top-level field (uses `jq` if present,
  with a limited flat-JSON `grep`/`sed` fallback). Returns `0` on success, `1` if
  missing, `2` if file not found.
- **`write_json [KEY VALUE ...]`** — Emits a flat JSON object of **string values only**
  (escapes `\` and `"`; does not escape newlines/tabs or support nested objects/numbers).
  Prefer `jq -n --arg ...` for real JSON output.
- **`ensure_temp_dir [PREFIX]`** — Creates `/tmp/<prefix>.XXXXXX`, registers removal via
  `register_cleanup`, and prints the path on stdout. Note that `cleanup()` runs when a
  command substitution subshell exits — capture the path carefully or create the temp
  dir in the parent shell rather than inside `$(ensure_temp_dir)` if you need it to
  survive past the subshell!
