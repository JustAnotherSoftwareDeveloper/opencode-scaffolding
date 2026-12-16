# Architecture And Libraries

Centralized `scripts/node/` Bun + TypeScript package architecture, shared-by-default
capability design, small-file hygiene, automation-safety patterns, and workspace toolchain
contracts.

For general TypeScript source conventions, load `typescript-style-guide` and consult
`typescript-style-guide -> reference/module-structure-and-exports.md`. For general
`tsconfig`, Biome, and Bun toolchain mechanics, load `typescript-tooling-guide` and
consult `typescript-tooling-guide -> reference/tsconfig-and-typechecking.md`.

## Centralized `src/{lib,cli}` Layout

All executable Bun/TypeScript helper scripts live exclusively under centralized
`scripts/node/` (never inside `skills/<name>/`). Bun runs TypeScript directly with no
build step:

```text
scripts/node/
  package.json                # type: module, bun scripts, cleye + ecosystem deps
  bunfig.toml                 # enforced 100% unit coverage thresholds
  biome.json                  # formatter + linter over src/ and tests/
  tsconfig.json               # ESNext, bundler, strict: true over src/ and tests/
  src/
    cli/                      # one thin registered cleye adapter file per CLI (<= ~80-120 lines)
      <kebab-name>.ts
    lib/                      # expansive, shared-by-default capability library layer
      shared/                 # strictly domain-neutral primitives reused across capabilities
        index.ts              # explicit named re-exports only (no export *)
        exit-codes.ts         # generic ExitCode (OK=0, RUNTIME=1, USAGE=2, ENV=3)
        errors.ts             # die / formatError
        paths.ts              # safe path containment + atomic file writes
      <capability>/           # reusable domain capability package (NOT 1:1 per CLI)
        index.ts              # explicit named re-exports only (no export *)
        types.ts              # small single-responsibility module (~50-250 lines)
        parse.ts
        rules.ts
        format.ts
  tests/
    <capability>/             # unit tests mirroring capability submodules
      *.test.ts
    <cli>.cli.test.ts         # Bun.spawnSync CLI integration tests
```

## Shared-By-Default Library Design

Design `src/lib/` as an expansive, reusable internal library rather than isolated
per-command scripts:

- **Organize by capability, never 1:1 by CLI name:** Multiple CLIs should compose the
  same capability packages (for example, shared Markdown AST parsing, heading outline
  extraction, and rule evaluation). Never create `src/lib/<cli-name>/core.ts` by reflex.
- **Explicit public facade in `src/lib/<capability>/index.ts`:** Re-export the
  capability's stable functions, interfaces, and error classes using explicit named
  re-exports (`export { extractHeadings, OutlineInputError } from "./extract.ts"` and
  `export type { HeadingEntry } from "./types.ts"`). Avoid wildcard `export *` so public
  surfaces stay readable and Biome-clean. CLIs and sibling capabilities import from
  `../lib/<capability>/index.ts` (or `@node/lib/<capability>/index.ts`), never reaching
  into private submodules.
- **Strict domain-neutrality in `src/lib/shared/`:** Place helpers in `src/lib/shared/`
  only when they are domain-neutral and reused across capabilities (generic exit codes
  `0/1/2/3`, stderr error formatting, atomic writes, path containment). Never leak
  script-specific constants (such as linter-only exit-code names or exempted paths) into
  `src/lib/shared/` — keep those inside their owning `src/lib/<capability>/`.
- **Pure, process-free library boundary:** Keep `src/lib/` free of `process.exit()` and
  `cleye` parsing. Return typed values or throw typed domain error classes (`Error`
  subclasses) and translate them at the single `src/cli/` boundary.

## Small-File Hygiene

Large monolithic TypeScript files degrade readability and make 100% unit testing
painful. Enforce crisp module boundaries:

- **Thin CLI adapters (`src/cli/<kebab-name>.ts`):** Target **≤ 80–120 lines**. Parse
  arguments, call `src/lib/<capability>/index.ts`, emit pure stdout and `Error:` stderr,
  and map domain errors to exit codes — zero business logic.
- **Focused capability modules (`src/lib/<capability>/*.ts`):** Target **~50–250 lines**
  per file with one clear responsibility (`types.ts`, `parse.ts`, `rules.ts`,
  `format.ts`). Treat **~300 lines** as a soft split trigger before a module grows into a
  monolith; never ship 500–1,000+ line script files.
- **Tiny single-file exception:** A genuinely small single-concern helper (< ~150 lines)
  may live as `src/lib/<capability>.ts` initially; promote it to
  `src/lib/<capability>/index.ts` + focused submodules as soon as it gains a second
  concern.
- **Mirrored test modules:** Split unit test files by capability submodule rather than
  appending every test into one oversized file.

## Bun, Biome, And Automation-Safety Contracts

- **Built-in and relative imports:** Prefix every Node built-in with `node:` (`node:fs`,
  `node:path`, `node:os`). Include the `.ts` extension on all local relative imports
  (`../lib/shared/index.ts`).
- **Bun and Biome sharp edges:**
  - Never use non-null assertions (`value!`) — Biome enforces `noNonNullAssertion` as an
    error.
  - Never use `const enum` (breaks under Bun / isolated transpilation); use `as const`
    objects or regular `enum`.
  - Add explicit parameter and return types on exported functions and narrow `catch (err:
    unknown)` explicitly.
- **Locale-independent sorting:** Never rely on bare `Array.prototype.sort()` or
  `localeCompare()` for deterministic output; use code-unit ordering:
  ```ts
  const sorted = [...items].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  ```
- **Atomic file writes:** Write UTF-8 content to a sibling temp file in the destination
  directory and swap with `renameSync(tmpPath, destPath)`, cleaning up the temp file on
  failure.
- **Path containment:** Resolve both root and target with `resolve()`, then verify
  `const rel = relative(resolvedRoot, resolvedTarget)` does not start with `".."` and
  satisfies `!isAbsolute(rel)`.

## Workspace Toolchain Contracts

- **`biome.json`:** `organizeImports.enabled: true`; `linter.rules.recommended: true`
  plus errors on `noUnusedVariables`, `noNonNullAssertion`, `useConst`, `noBannedTypes`;
  formatter 2-space indent, `lineWidth: 100`, double quotes, semicolons. Lint and format
  cover **both `src/` and `tests/`** (`biome check src/ tests/`).
- **`tsconfig.json`:** `target: "ESNext"`, `module: "ESNext"`,
  `moduleResolution: "bundler"`, `strict: true`, `noEmit: true`,
  `allowImportingTsExtensions: true`, `types: ["node", "bun"]`,
  `paths: { "@node/*": ["./src/*"] }`, `include: ["src/**/*.ts", "tests/**/*.ts"]`.
  `bun run --cwd scripts/node typecheck` checks **both `src/` and `tests/`**.
- **`package.json`:** `"type": "module"`, `"test": "bun test"`, `"test:unit:coverage"`
  (unit tests with enforced 100% coverage threshold), `"typecheck": "tsc --noEmit"`,
  `"lint": "biome check src/ tests/"`, `"lint:fix": "biome check --write src/ tests/"`.
  Register CLIs under `"scripts"` as `"<name>": "bun src/cli/<name>.ts"` (or an existing
  family prefix such as `"lint:md"`). Never append `&& bun test ...` to `"test"`.
- **`bunfig.toml`:** Enforces **100% unit line and function coverage** for the unit test
  gate (`coverageThreshold = { lines = 1.0, functions = 1.0 }`).
