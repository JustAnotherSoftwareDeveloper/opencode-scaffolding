---
name: skill-script-node-writer
description: "Use when creating, editing, refactoring, or testing deterministic TypeScript/Bun helper scripts under scripts/node/ that require Node, npm, remark, or TypeScript ecosystem libraries."
selection:
  role: owner
  tags:
    actions: [create Node script, edit Node script, write Node script tests]
    inputs: [Node script requirements, existing scripts/node script]
    outputs: [deterministic TypeScript script, Bun test suite, package.json registration]
    topics: [OpenCode skill scripts, TypeScript Bun CLI automation]
    environments: [scripts/node, Bun, Biome]
    constraints: [Node ecosystem required, OpenCode scripts workspace]
  use_when:
    - "a deterministic helper script under scripts/node/ needing npm, remark, or TypeScript APIs must be created, edited, or tested"
  not_for:
    - "general-purpose helper scripts without Node ecosystem needs (use skill-script-python-writer)"
    - "general user TypeScript or Node.js projects outside scripts/node/"
class: operation
---

# Deterministic TypeScript Script Implementation And Testing

Create, edit, refactor, or expand Bun test coverage for deterministic TypeScript helper
scripts under `scripts/node/`. Choose Node/Bun only when core logic needs an npm or JS
ecosystem library (`remark`, `mdast`, TypeScript compiler API, JS/TS AST tooling) with
no clean Python equivalent; default general scripting to `skill-script-python-writer`.
One owner handles the CLI entry point, library modules, `package.json` registration, and
`bun:test` verification end-to-end.

## Inputs And Blocked Conditions

Infer create, edit, or test-only work from the request and repository state. Establish:

- **Script identity:** Kebab-case entry-point name (e.g., `lint-md`) or existing path
  under `scripts/node/src/cli/` or `scripts/node/src/lib/`.
- **Ecosystem justification (for new scripts):** Confirm why Python cannot cleanly solve
  the task (specific npm/remark/TS library required).
- **Requested behavior and I/O contract:** Arguments, flags, stdin/file inputs, stdout
  format, stderr `Error:` behavior, exit codes, and required packages.

Return `BLOCKED:` only for genuinely missing required inputs or conflicts:

- `BLOCKED: Missing script identity — specify the target script under scripts/node/.`
- `BLOCKED: Missing requested behavior — specify the behavior or test change required.`
- `BLOCKED: Target script <name> not found under scripts/node/ for edit or test work.`
- `BLOCKED: New npm dependency <pkg> requires explicit authorization.`

## Procedure

1. **Inspect the baseline and confirm runtime fit.** Read `scripts/node/package.json`,
   `biome.json`, `tsconfig.json`, existing `src/cli/` and `src/lib/` modules, and paired
   tests under `tests/`. For new scripts with no Node ecosystem requirement, stop and
   route to `skill-script-python-writer`.
2. **Design the deterministic contract and layout.** Define CLI arguments, flags, stdout
   schema (JSON or explicit text), stderr `Error:` diagnostics, and exit codes. Place
   pure core logic under `src/lib/<domain>/` (or a single file for small helpers) and
   keep `src/cli/<kebab>.ts` as a thin `cleye` adapter. Consult
   [Workspace And Tooling](reference/workspace-and-tooling.md) and
   [CLI And TypeScript](reference/cli-and-typescript.md).
3. **Implement core logic and `cleye` adapter.** Use `node:` built-in prefixes, `.ts`
   extensions on relative imports, explicit return types on exported functions,
   locale-independent sorting, and `unknown` narrowing in `catch`. Forward
   `process.argv.slice(2)` into `cli(..., undefined, userArgv)` when handling `--` or
   leading-dash filenames.
4. **Update `package.json` cleanly.** Add or update only the script's CLI entry under
   `"scripts"` (e.g., `"<name>": "bun src/cli/<name>.ts"`). Leave `"test": "bun test"`
   unchanged — Bun auto-discovers `tests/**/*.test.ts`. Install approved dependencies
   with `bun add --cwd scripts/node`.
5. **Write or update unit and CLI tests.** Add direct unit tests in
   `tests/<name>.test.ts` and `Bun.spawnSync` CLI integration tests in
   `tests/<name>.cli.test.ts` using per-test `withTempDir` cleanup. Avoid `mock.module()`
   (leaks globally across Bun test files); prefer dependency injection or `spyOn` with
   `mock.restore()`. Consult
   [Testing And Verification](reference/testing-and-verification.md).
6. **Run full verification.** Execute from the repo root:
   - `bun run --cwd scripts/node typecheck`
   - `bun run --cwd scripts/node lint` (or `lint:fix` then re-check `lint`)
   - `bun run --cwd scripts/node test`
   - `bun run --cwd scripts/node test:coverage` — inspect uncovered lines in the table
     directly because Bun exits `0` without a `bunfig.toml` threshold
   - `bun run --cwd scripts/node <script-name> --help` (exits `0`)
   Remediate failures within scope. Report `PARTIAL` only on external blockers or
   pre-existing unrelated failures.

## Gotchas

- **Named `cleye` import:** Always write `import { cli } from "cleye"` (not a default
  import).
- **Bun strips leading `--`:** `bun run script.ts -- -file.md` consumes the first `--`;
  pass `process.argv.slice(2)` to `cli(..., undefined, userArgv)` when supporting
  leading-dash paths or NUL path streams.
- **`tsc` excludes `tests/`:** `scripts/node/tsconfig.json` includes `src/**/*.ts` and
  excludes `tests/`; `typecheck` validates `src/` only, so keep test types clean too.
- **`mock.module()` leaks globally:** In `bun:test`, `mock.module()` mutates the shared
  module cache across all test files in the run — use DI or `spyOn` + `mock.restore()`.
- **No `c8` coverage pragmas:** Bun uses JavaScriptCore native coverage (not `c8`), and
  `bun test --coverage` exits `0` even with uncovered lines unless `bunfig.toml` sets a
  threshold.

## Expected Output

Return the canonical worker result envelope (`schemas/worker-result.schema.json`) with a
concise `## Deliverable` listing files created or edited under `scripts/node/`, any
`package.json` or CLI contract changes, and the exact verification commands and coverage
observations.

## References

- [Workspace And Tooling](reference/workspace-and-tooling.md) — Real `scripts/node/`
  layout, resolver order, ground-truth `biome.json`/`tsconfig.json`/`package.json`
  settings, and actual `src/lib/shared/` inventory.
- [CLI And TypeScript](reference/cli-and-typescript.md) — TypeScript/Bun idioms,
  `cleye` + Bun `--` handling, exit-code selection, determinism, and a Biome/`tsc`-clean
  example.
- [Testing And Verification](reference/testing-and-verification.md) — `bun:test` unit
  and `Bun.spawnSync` CLI patterns, temp-dir isolation, `mock.module()` avoidance,
  `process.exit` spying, and JSC coverage verification.
