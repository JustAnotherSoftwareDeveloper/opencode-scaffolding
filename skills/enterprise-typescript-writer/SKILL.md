---
name: enterprise-typescript-writer
description: "Use when creating, modifying, refactoring, testing, configuring quality/dependencies, containerizing, or packaging any user TypeScript Bun or Node.js application, service, CLI, or library."
selection:
  role: owner
  tags:
    actions: [write TypeScript code, write TypeScript tests, configure TypeScript tooling, manage TypeScript dependencies, package npm library]
    inputs: [TypeScript project, Bun or Node.js project, feature or bugfix request, architecture or tooling request]
    outputs: [enterprise TypeScript implementation, verified tests, quality and build evidence]
    topics: [enterprise TypeScript, Bun, Node.js, Biome, Vitest, Hono, Fastify, Drizzle, Zod, Docker, npm packaging]
    environments: [TypeScript application, Bun service, Node.js service, TypeScript CLI, npm library]
    constraints: [TypeScript-only scope, bounded authorized changes, verify locally, respect existing project conventions]
  use_when:
    - "a request builds, edits, tests, lints, manages deps for, containerizes, or packages a user TypeScript project"
  not_for:
    - "creating or editing OpenCode repo scripts under scripts/node/ (use skill-script-node-writer)"
    - "planning or decomposing a TypeScript project without edits (use typescript-domain-planning)"
    - "standalone JavaScript authoring, allowJs/checkJs checking, or JSDoc-typed .js files"
class: operation
---

# Enterprise TypeScript Writer

Single operational owner for TypeScript-only user applications, services, CLIs, libraries,
and monorepos targeting Bun or Node.js 22/24 LTS. Infers scope directly from the request
or task packet (greenfield setup, feature/bugfix + tests, standalone test suite work,
`tsconfig`/Biome/ESLint/CI setup, dependency/lockfile updates, Dockerfiles, or npm package
build and tarball verification) — no mode flag or cross-skill handoff is required.

Scope is strictly **TypeScript-only** (`.ts`, `.mts`, `.cts`, `.tsx`, plus manifests,
configs, and build/container files). Standalone JavaScript authoring, `allowJs`/`checkJs`,
and JSDoc-typed `.js` files are out of scope. OpenCode's own maintenance utilities under
`scripts/node/` remain owned by `skill-script-node-writer`.

## Passive Guides By Domain

This skill stays intentionally thin; all deep standards live in four orthogonal passive
documentation guides. Use guides assigned in the task packet, or load an additional guide
via the `skill` tool when execution genuinely requires it (and record it in
`skillsLoaded.documentation`):

- **`typescript-style-guide`:** Code-level craft — `index.ts` capability facades, `as const`
  unions, Zod v4 boundaries, strict typing/generics, class/receiver/value traps, domain
  errors and `using`/`AbortSignal`, async/Pino idioms, code-level test craft, and
  anti-LLM-slop rules.
- **`typescript-architecture-guide`:** High-level design — `src/lib/<capability>/` + thin
  adapters, `clig.dev` CLIs, Hono on `Bun.serve` & Fastify v5 services, Drizzle/PostgreSQL
  migrations, BullMQ workers/resilience, Bun vs. Node 22/24 runtime/concurrency mechanics,
  Pino + OpenTelemetry observability, OWASP security/config, and multi-stage Bun/Node
  Dockerfiles.
- **`typescript-tooling-guide`:** Tooling & delivery — Bun (`bun.lock`, `bunfig.toml`,
  `trustedDependencies`, workspaces/catalogs) and `pnpm` 10+, library selection, strict
  `tsconfig.json`, Biome v2 & ESLint Flat Config, `tsdown`/`bun build`, `exports`/`.d.mts`,
  `publint`/`attw`, CI, and npm OIDC Trusted Publishing.
- **`typescript-testing-guide`:** High-level test architecture — test layers and verified
  fakes, `bun test` / Vitest v3–4 / `node:test` isolation, Testcontainers + MSW v2 +
  in-process HTTP seams, async/CLI testing, `fast-check`/contract/StrykerJS mutation
  testing, and coverage/CI matrices.

## Blocked Conditions

Return `BLOCKED:` before side effects only for genuine blockers:

- `BLOCKED: Missing target project or actionable behavior — specify the repository and requested outcome.`
- `BLOCKED: Request targets standalone JavaScript or allowJs/checkJs source work outside TypeScript-only scope.`
- `BLOCKED: Missing required runtime or toolchain (<tool>) and installing it is outside scope.`
- `BLOCKED: Breaking public API, database schema contraction, or unrequested runtime/manager migration requires explicit approval.`
- `BLOCKED: External npm publication or deployment requires explicit release authorization.`

## Procedure

1. **Inspect repository reality before editing.** Read `package.json`, `tsconfig.json`,
   lockfiles (`bun.lock`, `pnpm-lock.yaml`, `package-lock.json`, `yarn.lock`),
   `bunfig.toml`, linter configs (`biome.json`, `eslint.config.*`), test configs
   (`vitest.config.*`), and affected callers/tests. Confirm the active runtime and package
   manager (`bun --version` or `node -v`) rather than inferring them from a lockfile alone.
2. **Consult the relevant passive guide(s).** Open only the 1-hop `reference/*.md` files
   needed for the task's actual domains (for example,
   `typescript-style-guide -> reference/data-modeling-and-boundaries.md`,
   `typescript-architecture-guide -> reference/web-services-and-apis.md`,
   `typescript-tooling-guide -> reference/package-managers-and-workspaces.md`, or
   `typescript-testing-guide -> reference/databases-and-external-seams.md`).
3. **Honor brownfield conventions or apply Bun-first greenfield defaults.** Preserve an
   existing repository's runtime, package manager, test runner, linter, module resolution,
   and public API contracts unless migration is explicitly authorized. For greenfield
   projects, default to **Bun 1.2/1.3+**, `bun.lock`, `bunfig.toml`, strict
   `tsconfig.json`, Biome v2, `bun test`, and `src/lib/<capability>/` + `src/lib/shared/`
   + thin adapters (`src/cli/`, `src/api/`, `src/workers/`) — or `src/index.ts` + explicit
   `exports` over `src/lib/<capability>/` for published npm libraries.
4. **Implement clean, bounded TypeScript production and test changes.** Keep modules
   cohesive (~50–250 lines, split around ~300), validate untrusted edge data with Zod v4
   into narrow immutable domain types, inject collaborators via interfaces at one
   composition root, and pair behavior changes with deterministic tests (reproducing
   defects first on bugfixes). Keep unrelated code untouched.
5. **Reconcile dependencies, tooling, Dockerfiles, or package artifacts when in scope.**
   Use the project's package manager (`bun add`/`bun install`, `pnpm add`, `npm install`)
   rather than hand-editing lockfiles; keep lifecycle scripts locked down
   (`trustedDependencies` / `onlyBuiltDependencies`). When packaging libraries, run `tsdown`
   / build, inspect the real packed `.tgz` (noting `pack --dry-run` still runs `prepack`
   unless `--ignore-scripts`), and verify with `publint`, `attw --pack .`, and a clean
   consumer install outside the checkout.
6. **Run the full applicable verification ladder and fix scoped failures.** Execute the
   project's configured checks in order:
   - Type checking: `tsc --noEmit` (confirming `src/` and `tests/` membership)
   - Formatting & linting: `biome check src/ tests/` (or project ESLint/Prettier check)
   - Tests & coverage: targeted suite during iteration, then full applicable unit/
     integration suite and coverage thresholds (`bun test --coverage`, Vitest, or
     `node --test --experimental-test-coverage`)
   - Lock, security, & artifact checks (when touched): `--frozen-lockfile`, audit,
     `publint` + `attw --pack .` + clean consumer smoke test, or `docker build` smoke test.
   Distinguish scoped passes from pre-existing unrelated failures or unavailable checks;
   report `PARTIAL` only if an external blocker prevents a clean pass.

## Gotchas

- **TypeScript checking does not prove runtime execution:** Node's native type-stripping
  ignores `tsconfig.json` and rejects non-erasable syntax (`enum`, parameter properties),
  and `moduleResolution: "bundler"` permits extensionless imports Node ESM rejects.
- **Static types vanish at runtime:** Never trust `as T` or `JSON.parse()` on untrusted
  HTTP, CLI, queue, env, or file input — validate explicitly at the boundary.
- **`bun test` `mock.module()` leaks across test files:** It mutates the global module
  cache; prefer dependency injection, `spyOn` + `mock.restore()`, or `bunfig.toml` preload.
- **Do not call `process.exit()` in libraries or before flushing stdout:** Set
  `process.exitCode` and let streams drain; handle `EPIPE` in CLIs.
- **`npm pack --dry-run` and `bun pm pack --dry-run` still execute lifecycle scripts:**
  Pass `--ignore-scripts` if you only want to inspect files without running `prepack`.

## Expected Output

Return the canonical worker result envelope (`schemas/worker-result.schema.json`) with a
concise `## Deliverable` summarizing behavioral, architectural, tooling, or test changes,
modified paths, active runtime/package manager, exact verification commands run with
results, and any remaining gaps or pre-existing unrelated failures.
