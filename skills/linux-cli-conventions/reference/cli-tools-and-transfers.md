# CLI Tools And Transfers

Use this reference for high-leverage flags and common failure modes across everyday GNU
Linux CLI utilities and file-transfer tools.

## `jq` (JSON Processing)

- **Pass shell variables with `--arg` / `--argjson`:** Never interpolate shell variables
  into the `jq` filter string; quotes or backslashes break syntax or inject JSON.
  `--arg` binds a JSON string; `--argjson` binds a typed JSON literal (number, boolean,
  object, or array).

```sh
jq --arg name "$user" --argjson retries 3 '.user = $name | .retries = $retries' cfg.json
```

- **Raw output and exit codes:** Pass `-r` to strip JSON quotes from string outputs.
  Pass `-e` when using `jq` as a condition so `false` or `null` exits `1` instead of `0`.
- **Safe defaults and filtering:** Use `// "default"` for null/false fallback, and
  `select(...)` (which emits `empty`, not `null`) when filtering arrays or streams. Use
  `-n` (`--null-input`) to construct JSON from scratch without reading stdin.

## `rg` And `fd` (Fast Search)

- **Hidden and gitignored files are skipped by default:** An empty `rg` or `fd` result
  does *not* mean a string or file is absent — `.env`, `.github/`, `build/`, and
  `.gitignore`d paths are omitted silently.
  - Include dotfiles: `rg --hidden <pat>` / `fd -H <pat>`.
  - Ignore `.gitignore` too: `rg -u <pat>` (use `-uu` for both hidden and gitignored,
    `-uuu` to include binary files).
- **Avoid regex surprises:** Pass `-F` (`--fixed-strings`) when searching for literal
  code snippets containing brackets, dots, or `$`. Filter file sets with `--glob '*.py'`
  or `--glob '!vendor/**'`.

## `find` And `xargs`

- **Prefer `-exec ... {} +` over `xargs` for simple batching:** `find dir -type f -name
  '*.log' -exec rm -f -- {} +` batches paths safely without NUL-piping overhead, while
  `-exec ... {} \;` forks once per file.
- **Keep `-prune` clean:** `-prune` evaluates to true, so without `-o` it still prints
  the pruned directory. Pair it with explicit `-print` or an action on the right branch:

```sh
find . \( -name .git -o -name node_modules \) -prune -o -type f -name '*.json' -print
```

- **Safe parallel `xargs`:** Always pair GNU `xargs` with `-0 -r` (`--no-run-if-empty`)
  so empty inputs never invoke the target command with zero arguments. Add `-P "$(nproc)"`
  for parallel work and `-n` or `-I {}` when per-item placement is required (note `-I`
  disables batching and caps argument length).

## `rsync` (Incremental Sync)

- **Trailing slash changes semantics:** `rsync -a /src/dir/ /dst/dir/` syncs the
  *contents* of `dir` into `/dst/dir/`; omitting the trailing slash (`rsync -a /src/dir
  /dst/`) creates `/dst/dir`. Mismatching slashes with `-a` can overwrite the destination
  directory's own permissions (breaking strict directories like `~/.ssh`).
- **Preview destructive syncs first:** Always run `rsync -avh --delete --dry-run -i`
  (`-ni`) before committing `--delete`. The `-i` (`--itemize-changes`) output shows
  exactly what will be created, overwritten, or deleted (`*deleting`).
- **`--exclude` anchoring trap:** Exclude patterns match paths relative to the **transfer
  root**, never absolute host paths. `--exclude=/build/` skips only top-level `build/`;
  `--exclude=build/` skips `build/` at any depth; `--exclude=/home/user/src/build/`
  silently matches nothing. Respect `.gitignore` natively with `--filter=':- .gitignore'`.

## `tar` (Archives)

- **Inspect untrusted archives before extracting:** Run `tar -tf archive.tar.gz` first to
  catch **tar bombs** (files spilling directly into `$PWD` with no top-level folder) and
  path-traversal or symlink-escape entries (`../`, leading `/`).
- **Avoid root ownership surprises:** When run as root, GNU `tar` preserves archive
  UID/GID by default (`--same-owner`). Pass `--no-same-owner` when extracting untrusted
  or portable archives as root, and avoid `-P` (`--absolute-names`).
- **Keep streamed paths relative:** Use `-C` when piping archives over SSH so entries do
  not embed leading directory trees:

```sh
tar -C /srv/src -cf - . | ssh host 'tar -C /srv/dst -xf -'
```

## `curl` (HTTP Transfers)

- **Silent HTTP failure trap:** Plain `curl` exits `0` on HTTP 404/500 and writes the
  HTML error page to stdout (catastrophic when piped or redirected to a file). Use
  `curl -fsSL` for downloads (`-f` fail on 4xx/5xx, `-sS` quiet but show errors, `-L`
  follow redirects), or `--fail-with-body` when you want both non-zero exit and the API
  error payload.
- **Always bound network hangs:** Set `--connect-timeout 10 --max-time 60` in automation.
- **Payload and credential traps:** `-d` (`--data`) strips newlines from `@file` inputs;
  use `--data-binary @file` to preserve exact bytes. Avoid `-u user:pass` or bearer tokens
  directly on the command line (visible in `/proc/<pid>/cmdline`); pass headers/auth via
  stdin config (`curl -K -`) or `--netrc-file` with mode `0600`.

## `sed`, `awk`, And When To Switch To `python3`

- **GNU `sed` idioms:** Use alternate delimiters (`sed -i 's|/old/path|/new/path|g'`) to
  avoid backslash soup, and `-E` for extended regex. Never pass unescaped arbitrary
  variables into a `sed` replacement string (`&`, `\1`, and delimiter characters expand).
- **Escalation rule:** Switch to `python3` once an edit spans multiple lines, parses
  quoted CSV/YAML/TOML/XML, or builds complex JSON — shell quoting bugs waste more time
  than a 5-line Python script.

## Diagnostics And Control (`timeout`, `strace`, `lsof`, `tmux`)

- **`timeout -k`:** Plain `timeout 10s cmd` sends `SIGTERM` and still hangs if `cmd`
  ignores it. Add `-k 5s` (`timeout -k 5s 10s cmd`) to escalate to `SIGKILL`. Exit status
  is `124` on `SIGTERM` timeout and `137` if killed by `-k`.
- **`strace` child processes:** Always pass `-f` (`--follow-forks`) or `strace` misses
  child/worker processes. Scope noise with `-e trace=file`, `-e trace=network`, or
  `-e trace=process`, and increase string capture with `-s 256`.
- **`lsof` and `diff`/`patch`:** Use `lsof -nP -i :<port>` (skip slow DNS/port-name
  lookups) to find port holders and `lsof +D /path` to see what holds a directory busy.
  Test patches safely with `patch --dry-run -p1 < fix.patch`.
- **Non-interactive `tmux`:** Use `tmux new-session -d -s <name> '<cmd>'`,
  `tmux send-keys -t <name> ...`, and `tmux capture-pane -t <name> -p` rather than
  attaching interactively from an agent shell.
