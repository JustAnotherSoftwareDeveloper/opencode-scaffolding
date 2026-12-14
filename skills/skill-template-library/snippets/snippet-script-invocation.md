# Script Invocation

Replace `<...>` placeholders with concrete registered names before use. For runtime
selection and script-root resolution order, load `skill-architect` and read
`skill-architect -> platform-layout-and-discovery.md`.

## Python (Default)

```sh
uv run --project ~/.config/opencode/scripts/python <entry-point> [args]
```

- Entry points live in `src/cli/` (Click) and are registered in `[project.scripts]` in
  `scripts/python/pyproject.toml`.
- Domain logic lives in `src/lib/`; tests in `tests/` (pytest, 85% coverage target).

## Node / Bun

```sh
bun run --cwd ~/.config/opencode/scripts/node <script-name> [args]
```

- `<script-name>` is the key under `"scripts"` in `scripts/node/package.json` (may
  differ from the CLI filename stem, e.g., `lint:md` runs `src/cli/lint-md.ts`).
- CLI entry points use `cleye`; shared helpers live in `src/lib/shared/`.

## Shell (Bash via Make)

```sh
make -C ~/.config/opencode/scripts/shell <target> [args]
```

- Entry points live in `src/` (`#!/usr/bin/env bash`, `set -euo pipefail`), libraries in
  `lib/`, targets in `scripts/shell/Makefile`.

## Output Handling

- Capture stdout as structured output (JSON preferred).
- Treat non-zero exit as a failure or `BLOCKED` condition and surface stderr.
- Validate parsed output against the expected schema or handle empty output explicitly.
