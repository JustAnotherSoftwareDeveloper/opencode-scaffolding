# Bash Patterns And CLI

Real `set -euo pipefail` traps, macOS Bash 3.2 and GNU/BSD portability rules, accurate
ShellCheck policies, and CLI/JSON conventions for `scripts/shell/`.

## Strict-Mode Traps (`set -euo pipefail`)

Executable scripts under `src/` start with `#!/usr/bin/env bash` and `set -euo pipefail`.
Sourced libraries under `lib/` never call `set` (they inherit the caller's flags) and
never execute side effects at load time.

Avoid the six traps that routinely break strict Bash scripts:

- **`SC2155` (`local` / `readonly` masks command failure):**
  ```bash
  # Bad — exit status of $(cmd) is lost under set -e
  local result="$(run_check)"
  readonly SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

  # Good — split declaration from assignment
  local result
  result="$(run_check)"
  SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
  readonly SCRIPT_DIR
  ```
- **Post-increment arithmetic at zero (`((count++))`):** When `count=0`, `((count++))`
  evaluates to `0`, which Bash treats as exit status `1` and immediately aborts under
  `set -e`. Write `count=$((count + 1))` or `((++count))`.
- **`set -e` is disabled inside conditional functions:** Calling `if my_func; then` or
  `my_func || handle_err` silently disables `errexit` for the entire call tree inside
  `my_func`. Check return codes explicitly inside helper functions that may be called in
  conditions.
- **`SIGPIPE` (`141`) and `grep` no-match (`1`) under `pipefail`:**
  - `grep -q pattern file` returns `1` on no match; guard with `if grep -q -- ...; then`
    or `count="$(grep -c -- ... || true)"`.
  - When piping to `head -n 1`, the upstream command can receive `SIGPIPE` (`141`).
    Prefer reading one line in Bash (`IFS= read -r first < <(cmd)`) or handling
    non-zero status explicitly.
- **Unmatched globs stay literal in Bash:** Always check before iterating:
  ```bash
  files=("${dir}"/*.sh)
  if [[ ! -e "${files[0]}" && ! -L "${files[0]}" ]]; then
  	files=()
  fi
  ```
- **Empty arrays under `set -u` on Bash 3.2:** Expanding `"${arr[@]}"` when `arr=()`
  crashes with `unbound variable` on Bash 3.2 through 4.3 (including macOS system Bash).
  Guard every potentially empty array expansion:
  ```bash
  for item in ${items[@]+"${items[@]}"}; do
  	printf '%s\n' "${item}"
  done
  ```

## macOS Bash 3.2 And GNU/BSD Portability

All `scripts/shell/` scripts must run cleanly on macOS system Bash 3.2 and Linux Bash 5+.

### Features Unavailable In Bash 3.2 (Do Not Use)

- `declare -A` (associative arrays)
- `mapfile` / `readarray` (Bash 4+)
- `[[ -v var ]]` (use `[[ -n "${var+x}" ]]` to test whether `var` is set)
- `**` globstar, `${var,,}` / `${var^^}` case modification, `$EPOCHSECONDS`, `|&`

### Portable Replacements

- **Read lines into an array (replaces `mapfile` and satisfies `SC2207`):**
  ```bash
  lines=()
  while IFS= read -r line || [[ -n "${line}" ]]; do
  	lines+=("${line}")
  done <"${input_file}"
  ```
- **Portable script directory (no `readlink -f`):**
  ```bash
  SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
  readonly SCRIPT_DIR
  ```
- **Portable temp directory:** `mktemp -d "${TMPDIR:-/tmp}/opencode.XXXXXX"`.
- **Portable in-place edits (avoid GNU vs. BSD `sed -i` differences):** Write to a
  temp file in the same directory and `mv -- "${tmp}" "${target}"`.
- **GNU vs. BSD `date` / `stat`:** Probe `date --version >/dev/null 2>&1` before
  branching (`date -d` on GNU vs. `date -v` on BSD; `stat -c '%Y'` on GNU vs.
  `stat -f '%m'` on BSD).
- **Deterministic sorting and safe paths:** Use `LC_ALL=C sort` for locale-independent
  ordering, `find ... -exec cmd {} +` instead of parsing `ls`, and `--` before every
  user-supplied path (`rm -rf --`, `mkdir -p --`, `grep --`).

## Accurate ShellCheck Policies

`make -C scripts/shell lint` runs `shellcheck -x -S warning` on `src/*.sh`, `lib/*.sh`,
and `lib/*/*.sh`:

- **`SC2155`:** Declare `local`/`readonly` separately from `$(...)` assignments.
- **`SC2086` / `SC2206` / `SC2207`:** Quote every variable expansion; build arrays with
  `while IFS= read -r` (Bash 3.2-safe) instead of unquoted command substitution.
- **`SC2181`:** Test commands directly (`if cmd; then`), not `if [ $? -eq 0 ]; then`.
- **`SC2312`:** Avoid masking return values inside process substitutions `<(...)`; run
  commands separately when their exit status matters.
- **`SC1090` / `SC1091`:** Add `# shellcheck source=../lib/...` above dynamic `source`
  lines.
- **Sourced library header:** Start every `lib/*.sh` file with `# shellcheck shell=bash`.
- **Justified disables:** Any `# shellcheck disable=SCXXXX` requires an inline reason
  comment.

## CLI, Naming, And Safe JSON Contract

- **Function naming:** Script-level functions use `snake_case` (`parse_args`, `main`);
  library functions use `namespace::func` (`tool_versions::report`); internal helpers
  start with `_`; constants use `UPPER_CASE` with `readonly`.
- **Short and long option parsing (Bash 3.2-safe):** Use `while getopts ":ho:v-:" opt`
  handling `-)` for `--help`, `--verbose`, `--opt=val`, and `--opt val` (consuming the
  next arg via `${!OPTIND:-}` and incrementing `OPTIND`).
- **`--help` convention:** For **new** scripts, print usage to **stdout** and exit
  `EXIT_SUCCESS` (`0`) with no `ERROR:` prefix (matching Click, cleye, and standard Unix
  CLIs). Only invalid options/arguments print `ERROR: ...` + usage to stderr and exit
  `EXIT_USAGE` (`2`). When editing legacy scripts (such as `tool-versions.sh`) whose
  tests assert exit `2` on `--help`, preserve their existing contract unless explicitly
  asked to change it.
- **Safe JSON emission:** Prefer `jq -n --arg ...` for any JSON containing dynamic
  strings, nested objects, arrays, numbers, or booleans:
  ```bash
  jq -n \
  	--arg status "ok" \
  	--arg input "${input_file}" \
  	--argjson count "${line_count}" \
  	'{status: $status, input: $input, count: $count}'
  ```
  Use `io.sh`'s `write_json` only for simple flat string maps when `jq` is unavailable.
  Never interpolate untrusted variables into `printf '{"input":"%s"}\n' "${input}"`.
- **Stderr diagnostics:** Use `common.sh`'s `die`, `err`, and `info` (`ERROR: ` /
  `INFO: ` on stderr) so stdout remains pure machine-readable output.
