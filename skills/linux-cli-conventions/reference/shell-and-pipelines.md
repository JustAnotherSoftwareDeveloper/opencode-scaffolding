# Shell And Pipelines

Use this reference for GNU/Linux Bash execution semantics, non-interactive hangs,
pipeline exit codes, redirection order, quoting, locale, and `sudo` environment behavior.

## Non-Interactive Execution And Buffering

Commands that behave cleanly in an interactive terminal often hang or buffer when run
from an agent subprocess, cron job, or CI runner:

- **Disable pagers explicitly:** Tools like `systemctl`, `journalctl`, `git`, and `man`
  can still spawn `less` when stdout is attached to a PTY. Pass `--no-pager` or export
  `PAGER=cat GIT_PAGER=cat SYSTEMD_PAGER=cat`.
- **Suppress ANSI noise and prompts:** Export `NO_COLOR=1 TERM=dumb` for clean machine
  output, and `DEBIAN_FRONTEND=noninteractive` before any `apt-get` or `dpkg` invocation.
- **Line-buffer piped streams:** C stdio and Python switch from line buffering on a TTY
  to 4–8 KB block buffering when piped, making `cmd | grep` or `cmd | tee` appear stuck.
  Wrap producers with `stdbuf -oL -eL <cmd>` (or `python3 -u`).

## Pipeline And Exit-Code Traps

- **`SIGPIPE` (`141`) under `set -o pipefail`:** When a downstream reader (`head -n 1`,
  `grep -q`, `sed -n '1p'`) exits early, the kernel sends `SIGPIPE` (`13`) to the
  upstream producer, causing exit status `141` (`128 + 13`). With `set -euo pipefail`,
  that kills the command even though the check succeeded.

```sh
# Fragile under set -o pipefail (large output triggers SIGPIPE 141):
journalctl -u app.service | grep -q 'ready'

# Safe: either capture/consume output, or check grep against a file/variable:
output=$(journalctl -u app.service --no-pager -n 200)
grep -q 'ready' <<<"$output"
```

- **Tri-state exit codes (`0` / `1` / `2`):** `grep`, `rg`, and `diff` exit `0` on
  match/identical, `1` on no-match/different (a normal result), and `2` on actual error.
  Under `set -e`, guard intentional non-matches so `1` does not abort execution while `2`
  still surfaces:

```sh
rc=0
grep -q 'pattern' file.txt || rc=$?
if (( rc > 1 )); then exit "$rc"; fi
```

- **`tee` masking upstream failures:** Without `set -o pipefail`, `failing_cmd | tee log`
  exits `0` because `tee` succeeded. Enable `set -o pipefail` or inspect `${PIPESTATUS[0]}`
  in Bash immediately after the pipeline.
- **Subshell variable loss in `cmd | while read`:** Each pipeline stage runs in a
  subshell in Bash by default, so variables mutated inside `while read` disappear after
  the loop. Feed the loop via process substitution (`while IFS= read -r line; do ...; done
  < <(cmd)`) or enable `shopt -s lastpipe` in non-interactive Bash 4.2+.

## Redirection Order And Same-File Truncation

- **Redirect left to right:** `cmd >out.log 2>&1` sends both stdout and stderr to
  `out.log`. Reversing them (`cmd 2>&1 >out.log`) points stderr at the original stdout
  before redirecting stdout to the file.
- **Never redirect into the file being read:** The shell opens and truncates `>file`
  *before* the command executes, so `sort data.txt > data.txt` or `jq '.a=1' cfg.json >
  cfg.json` destroys the input. Write to a temp file in the same directory and `mv` it
  into place (or pipe through `sponge` from `moreutils`).

## Quoting, Filenames, Locale, And Command Lookup

- **Leading-dash filenames:** A filename like `-rf` is parsed as an option unless
  preceded by `--` (`rm -- "$path"`, `grep -- "$pat" "$file"`) or a path prefix (`./*`).
- **Whitespace and newlines in paths:** Use NUL delimiters end-to-end (`find ... -print0`
  with `xargs -0 -r` or `while IFS= read -r -d '' path; do ...; done`).
- **Locale surprises:** `sort`, `uniq`, and regex ranges like `[a-z]` follow `LC_COLLATE`
  (in `en_US.UTF-8`, `[a-z]` often matches uppercase letters too). Prefix deterministic
  sorting, byte-level matching, or heavy `grep` scans with `LC_ALL=C` (or `LC_ALL=C.UTF-8`
  when UTF-8 text must stay valid).
- **Alias, function, and builtin shadowing:** A bare command name resolves in order:
  alias, shell function, builtin, then `PATH`. Inspect actual resolution with `type -a
  <name>` and bypass aliases/functions with `command <name>`.

## `sudo` Environment And Redirection Behavior

- **Shell redirection happens before `sudo`:** `sudo echo 'k=v' > /etc/app.conf` fails
  with `Permission denied` because your unprivileged shell opens `/etc/app.conf`.

```sh
# Correct: write through sudo tee (use -a to append)
printf '%s\n' 'k=v' | sudo tee /etc/app.conf >/dev/null
```

- **Environment stripping:** By default, `sudo` enables `env_reset` and overrides `PATH`
  with `secure_path`, dropping `~/.local/bin`, virtualenv bins, proxy vars, and user
  exports. Pass explicit per-command assignments (`sudo env FOO=bar <cmd>`) or absolute
  binary paths rather than assuming your shell's `PATH` carries over.
