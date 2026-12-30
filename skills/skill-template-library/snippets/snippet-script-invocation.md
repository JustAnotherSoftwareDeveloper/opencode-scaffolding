# Script Invocation

Replace `<...>` placeholders with concrete registered names before use. All executable
helper scripts live exclusively in centralized `scripts/{python,node,shell}/` — never
inside `skills/<name>/`. For runtime selection and script-root layout, load
`skill-architect` and read `skill-architect -> platform-layout-and-discovery.md`.

## Python (Default)

Invoke from the target repository root with `--project` so caller-relative paths
(`.tasks/`, `.plans/`, `.audit/`) resolve in the target repository:

```sh
uv run --project ~/.config/opencode/scripts/python <entry-point> [args]
```

Use `--directory` when running workspace tests or linters inside `scripts/python/`:

```sh
uv run --directory ~/.config/opencode/scripts/python pytest -q
```

- Thin per-CLI Click adapters live in `src/cli/` and are registered in `[project.scripts]`
  in `scripts/python/pyproject.toml`.
- Shared CLI transport lives in `src/cli/runtime.py`, and capability-oriented libraries
  live in `src/lib/<capability>/__init__.py` (including named Layer 0 modules
  `lib.errors`, `lib.fs`, `lib.markdown`, and `lib.json_schema`); tests live in `tests/`
  (pytest, 100% unit test coverage).

## Bun + TypeScript (Ecosystem-Only)

```sh
bun run --cwd ~/.config/opencode/scripts/node <script-name> [args]
```

- `<script-name>` is the key under `"scripts"` in `scripts/node/package.json` (for
  example, `lint:md` runs `src/cli/lint-md.ts`).
- Thin per-CLI `cleye` adapters live in `src/cli/`; shared capability libraries live in
  `src/lib/<capability>/index.ts` and `src/lib/shared/index.ts`; tests enforce 100% unit
  test coverage via `bun:test`.

## Shell (Last-Resort Bash 3.2 Via Make)

```sh
make -C ~/.config/opencode/scripts/shell run-<name>
```

- Thin entry points live in `src/` (`#!/usr/bin/env bash`, `set -euo pipefail`), minimal
  universal helpers live in `lib/shared/common.sh`, targets live in
  `scripts/shell/Makefile`, and Bats tests enforce 100% `bashcov` coverage.

## Output Handling

- Capture stdout as structured output (JSON preferred).
- Treat non-zero exit as a failure or `BLOCKED` condition and surface stderr.
- Validate parsed output against the expected schema or handle empty output explicitly.
