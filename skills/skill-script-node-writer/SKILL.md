---
name: skill-script-node-writer
description: "Use when creating, editing, refactoring, or testing centralized Bun + TypeScript helper scripts under scripts/node/ that require npm, remark, or TypeScript libraries, with expansive src/lib/ packages, thin cleye CLIs, and 100% unit test coverage."
selection:
  role: owner
  tags:
    actions: [create Node script, edit Node script, write Node script tests]
    inputs: [Node script requirements, existing scripts/node script]
    outputs: [shared TypeScript library, thin cleye CLI, 100% unit Bun suite]
    topics: [OpenCode skill scripts, TypeScript Bun CLI automation]
    environments: [scripts/node, Bun, Biome]
    constraints: [Node ecosystem required, 100% unit coverage]
  use_when:
    - "a Bun + TypeScript helper script or library under scripts/node/ needing npm, remark, or TS APIs must be edited or tested"
  not_for:
    - "general-purpose helper scripts without Node ecosystem needs (use skill-script-python-writer)"
    - "general user TypeScript or Node.js projects outside scripts/node/"
class: operation
---

# Deterministic Bun + TypeScript Script Implementation And Testing

Build, edit, refactor, or test deterministic Bun + TypeScript helper scripts and shared
libraries under centralized `scripts/node/`. Choose Bun/TypeScript only when core logic
needs an npm or JS ecosystem library (`remark`, `mdast`, TypeScript compiler API, JS/TS
AST tooling) with no clean Python equivalent; default general scripting to
`skill-script-python-writer`. One owner delivers the shared `src/lib/` capability
modules, thin per-CLI adapter under `src/cli/`, `package.json` registration, and 100%
unit `bun:test` coverage end-to-end.

All executable Bun/TypeScript helper scripts live exclusively in centralized
`scripts/node/` — never place `.ts` or `.js` scripts inside `skills/<name>/` or ad-hoc
repo folders.

For general TypeScript source conventions, load `typescript-style-guide`. For general
Bun/Node toolchain, `tsconfig`/Biome, or testing mechanics, load `typescript-tooling-guide`
and `typescript-testing-guide`. This skill owns only `scripts/node/` architecture,
shared-library boundaries, `cleye` CLI contracts, automation safety, and verification gates.

## Inputs And Blocked Conditions

Infer create, edit, or test-only work from the request and repository state. Establish:

- **Target identity:** Kebab-case CLI name (e.g., `lint-md`) or existing capability
  package/module under `scripts/node/src/lib/` or `src/cli/`.
- **Ecosystem justification (for new scripts):** Confirm why Python cannot cleanly solve
  the task (specific npm/`remark`/TypeScript library required).
- **Requested behavior and I/O contract:** Arguments, flags, stdin/file inputs, stdout
  format, stderr `Error:` behavior, exit codes, and required packages.

Return `BLOCKED:` only for genuinely missing required inputs or conflicts:

- `BLOCKED: Missing target identity — specify the CLI or library under scripts/node/.`
- `BLOCKED: Missing requested behavior — specify the behavior or test change required.`
- `BLOCKED: Target <name> not found under scripts/node/ for edit or test work.`
- `BLOCKED: New npm dependency <pkg> requires explicit authorization.`

## Procedure

1. **Confirm ecosystem fit and audit existing `src/lib/` capabilities.** Read
   `scripts/node/package.json`, `bunfig.toml`, `biome.json`, `tsconfig.json`, existing
   capability packages under `src/lib/`, `src/lib/shared/`, `src/cli/`, and `tests/`. For
   new scripts with no Node ecosystem requirement, stop and route to
   `skill-script-python-writer`. Extend or compose existing `src/lib/` capabilities before
   adding new packages.
2. **Design the shared-by-default library surface and thin `cleye` contract.** Place
   reusable domain logic in an expansive capability package (`src/lib/<capability>/index.ts`
   with explicit named re-exports backed by small focused `.ts` submodules, target
   ~50–250 lines per file, split around ~300 lines) and strictly domain-neutral
   primitives in `src/lib/shared/`. Keep one thin `cleye` adapter file per CLI in
   `src/cli/<kebab-name>.ts` (target ≤ 80–120 lines, zero business logic) exporting a
   unit-testable `run*()` entry guarded by `if (import.meta.main)`. Consult
   [Architecture And Libraries](reference/architecture-and-libraries.md) and
   [CLI Contract](reference/cli-contract.md).
3. **Implement small, pure, typed library modules and thin `cleye` adapter.** Use `node:`
   built-in prefixes, `.ts` extensions on relative imports, explicit return types on
   exported functions, locale-independent sorting, and typed domain errors in `src/lib/`
   (zero `process.exit()` in libraries). Forward `process.argv.slice(2)` into
   `cli(..., undefined, userArgv)` when handling `--` or leading-dash paths.
4. **Update `package.json` cleanly.** Register every CLI under `"scripts"` (e.g.,
   `"<name>": "bun src/cli/<name>.ts"`). Leave `"test": "bun test"` auto-discovery
   unchanged — never chain `&& bun test ...`. Install approved dependencies with
   `bun add --cwd scripts/node`.
5. **Write unit (100% coverage) and CLI integration tests.** Split unit tests to mirror
   capability submodules (`tests/<capability>/*.test.ts` or `tests/<capability>.test.ts`),
   cover both `src/lib/` and exported `src/cli/` `run*()` functions at 100% line and
   function coverage, and add `Bun.spawnSync` integration tests in
   `tests/<cli>.cli.test.ts` using per-test `withTempDir`. Avoid `mock.module()` (leaks
   globally across Bun test files); prefer DI or `spyOn` + `mock.restore()`. Consult
   [Testing And Coverage](reference/testing-and-coverage.md).
6. **Run the full verification ladder.** Execute from the repo root:
   - `bun run --cwd scripts/node typecheck` (`tsc --noEmit` over both `src/` and `tests/`)
   - `bun run --cwd scripts/node lint` (Biome over both `src/` and `tests/`; use
     `lint:fix` then re-check `lint` if needed)
   - `bun run --cwd scripts/node test:unit:coverage` (enforced **100% unit line and
     function coverage**)
   - `bun run --cwd scripts/node test` (full unit + CLI integration suite)
   - `bun run --cwd scripts/node <script-name> --help` (exits `0`)
   Fix failures within scope. Report `PARTIAL` only on external blockers or pre-existing
   unrelated failures.

## Gotchas

- **Do not mirror CLIs 1:1 into `src/lib/` silos:** Check existing `src/lib/` capability
  packages first and import from their `index.ts` named re-exports.
- **No monolith files:** Split capability modules around ~300 lines into small
  single-responsibility `.ts` files (`types.ts`, `parse.ts`, `rules.ts`, `format.ts`);
  never ship 500–1,000+ line script files.
- **Named `cleye` import and Bun `--` stripping:** Always write
  `import { cli } from "cleye"`, and pass `process.argv.slice(2)` into
  `cli(..., undefined, userArgv)` because `bun run script.ts -- -file.md` consumes the
  first `--`.
- **Keep `src/cli/` unit-testable with `if (import.meta.main)`:** Export a pure `run*()`
  function taking `userArgv` and injectable I/O so unit tests reach 100% coverage without
  subprocess overhead.
- **`mock.module()` leaks globally in `bun:test`:** It mutates the shared module cache
  across test files — use dependency injection or `spyOn` + `mock.restore()`.
- **No `c8` pragmas:** Bun uses JavaScriptCore native coverage enforced by `bunfig.toml`
  thresholds, not `c8`.

## Expected Output

Return the canonical worker result envelope (`schemas/worker-result.schema.json`) with a
concise `## Deliverable` listing files created or edited under `scripts/node/`, any
`package.json` or CLI contract changes, and the exact verification commands run with
pass/fail results.

## References

- [Architecture And Libraries](reference/architecture-and-libraries.md) — Centralized
  `src/{lib,cli}` Bun + TypeScript layout, shared-by-default capability packages
  (`index.ts` named re-exports), small-file hygiene, automation safety, and toolchain
  contracts.
- [CLI Contract](reference/cli-contract.md) — Thin `cleye` adapter rules, Bun `--`
  handling, stdout purity, generic exit codes, `if (import.meta.main)` unit-testable
  wiring, and a verified `remark` capability + CLI example.
- [Testing And Coverage](reference/testing-and-coverage.md) — Enforced 100% Bun unit
  coverage (`bunfig.toml`), `withTempDir` isolation, `mock.module()` avoidance,
  `process.exit` spying, `Bun.spawnSync` CLI tests, and verified examples.
