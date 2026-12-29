# Thin Shell Scripts Workspace (`scripts/shell/`)

Last-resort, `Makefile`-driven, macOS Bash 3.2-compatible helper scripts for OpenCode. Default general scripting to `scripts/python/` and npm/Markdown AST tooling to `scripts/node/`.

## Layout

```text
scripts/shell/
  Makefile                    # Shell-only targets (run-<name>, lint, format, test, 100% coverage, check)
  src/
    sync-service-env.sh       # Sync .env into the OpenCode background service (<= 150 lines)
    tool-versions.sh          # Thin CLI entry point (set -euo pipefail, <= 150 lines)
  lib/
    shared/
      common.sh               # Minimal universal primitives (EXIT_*, die/err/info, require, register_cleanup)
    tool-versions/
      core.sh                 # Bash 3.2-safe helper functions
  tests/
    setup.bash                # Unified Bats setup (/usr/lib/bats/* + BATS_TEST_TMPDIR)
    common.bats               # Unit tests for lib/shared/common.sh
    sync-service-env.bats     # Unit + CLI tests for sync-service-env.sh
    tool-versions.bats        # Unit + CLI tests for tool-versions.sh
```

## Verification & Invocation

```sh
make -C scripts/shell deps-check
make -C scripts/shell check
make -C scripts/shell run-sync-service-env
make -C scripts/shell run-tool-versions
```
