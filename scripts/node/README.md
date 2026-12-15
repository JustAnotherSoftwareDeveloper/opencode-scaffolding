# Bun + TypeScript Scripts Workspace (`scripts/node/`)

Centralized Bun + TypeScript helper scripts for OpenCode skills that require npm/JS ecosystem APIs (`remark`, `mdast`, TypeScript/AST tooling). General automation belongs in `scripts/python/`.

## Layout

```text
scripts/node/
  package.json          # Bun scripts & ecosystem dependencies
  bunfig.toml           # Enforced 100% unit line & function coverage thresholds
  biome.json            # Formatting & linting over src/ and tests/
  tsconfig.json         # strict: true over src/ and tests/
  bun.lock              # Tracked lockfile
  src/
    cli/                # Thin registered cleye adapters exporting run*() + if (import.meta.main)
      lint-md.ts
    lib/                # Expansive, shared-by-default capability packages
      shared/           # Strictly domain-neutral primitives (index.ts explicit exports)
      lint-md/          # Remark Markdown & proposal/skill linter (index.ts explicit exports)
  tests/
    unit/               # Enforced 100% line & function coverage
    integration/        # Bun.spawnSync CLI integration tests
    fixtures/           # Read-only test fixtures
```

## Verification

Run from the repository root (or via `make check-node`):

```sh
bun run --cwd scripts/node typecheck
bun run --cwd scripts/node lint
bun run --cwd scripts/node test:unit:coverage
bun run --cwd scripts/node test
```

## Invocation

```sh
bun run --cwd ~/.config/opencode/scripts/node lint:md -- <file-or-proposal-dir>
bun ~/.config/opencode/scripts/node/src/cli/lint-md.ts <file-or-proposal-dir>
```
