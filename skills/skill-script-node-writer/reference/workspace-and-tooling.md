# Workspace And Tooling

Ground-truth layout, resolver order, tooling configuration, and shared-library inventory
for `scripts/node/`.

## Script-Root Resolution And Layout

The checked-in resolver selects the Node scripts root in this order:

1. Non-empty `OPENCODE_SCRIPTS_NODE` environment variable.
2. Project-local `<project-root>/.opencode/scripts/node` when that directory exists.
3. Global fallback `~/.config/opencode/scripts/node`.

Directory layout:

```text
scripts/node/
  package.json              # type: module, bun scripts, cleye + remark deps
  biome.json                # formatter + linter (lineWidth 100, recommended + strict rules)
  tsconfig.json             # ESNext, bundler resolution, strict: true, src only
  src/
    cli/<kebab-name>.ts     # thin cleye CLI entry point
    lib/<domain>/           # cohesive core logic (or single file if small)
      core.ts
    lib/shared/             # small domain-neutral shared helpers
  tests/
    <name>.test.ts          # unit tests (direct imports)
    <name>.cli.test.ts      # CLI integration tests (Bun.spawnSync)
```

Size structure to complexity: do not create multi-file `src/lib/<name>/` directories or
barrel `index.ts` files for a small helper; import directly from concrete `.ts` files.

## Ground-Truth Tooling Configuration

Match the actual files checked into `scripts/node/` — do not invent disabled flags or
overwrite project-wide defaults unless explicitly requested:

- **`biome.json`:**
  - `organizeImports.enabled: true`
  - `linter.rules.recommended: true`, plus explicit errors on `noUnusedVariables`,
    `noNonNullAssertion`, `useConst`, and `noBannedTypes`
  - `formatter`: 2-space indentation, `lineWidth: 100`, Biome defaults (double quotes
    and semicolons — do **not** convert files to single quotes or semicolon-free style)
  - `files.include`: `["src/**/*.ts", "tests/**/*.ts"]`
  - Scripts: `bun run --cwd scripts/node lint` (`biome check src/`), `lint:fix`
    (`biome check --apply src/`). Also run `bunx --cwd scripts/node biome check tests/`
    when modifying tests.
- **`tsconfig.json`:**
  - `target: "ESNext"`, `module: "ESNext"`, `moduleResolution: "bundler"`, `strict: true`,
    `noEmit: true`, `allowImportingTsExtensions: true`, `types: ["node"]`,
    `paths: { "@node/*": ["./src/*"] }`
  - `include: ["src/**/*.ts"]`, `exclude: ["node_modules", "dist", "tests"]`
  - `bun run --cwd scripts/node typecheck` runs `tsc --noEmit` over `src/` only.
- **`package.json`:**
  - `"type": "module"`, `"test": "bun test"`, `"test:coverage": "bun test --coverage"`,
    `"typecheck": "tsc --noEmit"`, `"lint": "biome check src/"`
  - **Never append `&& bun test tests/<name>.test.ts` to `"test"`.** `bun test` already
    discovers every `*.test.ts` under `tests/`; chaining runs tests twice.
  - Register CLI scripts as `"<name>": "bun src/cli/<name>.ts"` (or a colon namespace
    matching an existing family like `"lint:md"`).

## Real `src/lib/shared/` Inventory And Caveats

Inspect existing shared modules before reusing or adding to `src/lib/shared/`:

- **`src/lib/shared/exit-codes.ts`** — Exports regular `enum ExitCode` (`CLEAN = 0`,
  `VIOLATIONS = 1`, `CONFIG_ERROR = 2`, `INVALID_INPUT = 3`).
  - *Caveat:* These names are linter-specific (originating from `lint-md`). Reuse
    `ExitCode` for linter-style tools, but for non-linter CLIs define a clean domain
    `as const` exit-code object (`OK: 0`, `RUNTIME_ERROR: 1`, `USAGE_ERROR: 2`,
    `ENV_ERROR: 3`) instead of forcing `VIOLATIONS`.
- **`src/lib/shared/format.ts`** — Exports `formatViolation(filePath, line, column, ruleId, message): string` and `die(message: string, code: ExitCode): never`
  (writes `message + "\n"` to `process.stderr` and calls `process.exit(code)`).
- **`src/lib/shared/path.ts`** — Exports `resolveTarget(argv: string[]): string | null`,
  `isExempted(resolvedPath: string): boolean`, and legacy `EXEMPTED_PATH`.
  - *Caveat:* `EXEMPTED_PATH` is legacy `lint-md` configuration; keep new
    script-specific constants inside their own `src/lib/<domain>/` module.

Keep `src/lib/shared/` strictly for small, domain-neutral utilities reused across
multiple scripts, with no CLI entry points and no manually maintained consumer-list
docstrings.
