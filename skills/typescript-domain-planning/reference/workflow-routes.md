# TypeScript Workflow Routes

Concrete slice blueprints for common TypeScript engineering workflows across Bun-first
greenfield projects and Node.js 22/24 LTS systems. Apply these domain patterns alongside
`task-contract` (which owns generic vertical slicing, `dependencies`, and `skills[]`
rules). Every slice assigns `enterprise-typescript-writer` plus 1–2 passive guides.

## 1. Setting Up A New TypeScript Project (Greenfield)

Use when bootstrapping a new TypeScript application, service, CLI, or library from scratch.

1. **Slice 1 — Project Scaffold, Toolchain, And Quality Gates:**
   - **Guides:** `typescript-tooling-guide`, `typescript-architecture-guide`
   - **Scope:** Initialize `package.json` (`"type": "module"`), `bun.lock` (or `pnpm-lock.yaml`
     when targeting Node-first), `bunfig.toml` (`minimumReleaseAge`, `coverageThreshold`),
     strict `tsconfig.json` (`strict`, `noUncheckedIndexedAccess`, `verbatimModuleSyntax`,
     `erasableSyntaxOnly`, covering both `src/` and `tests/`), Biome v2 (`biome.json` with
     `types` domain), `src/lib/shared/`, first capability skeleton, `tests/unit/` +
     `tests/integration/`, and optional CI / `.dockerignore` / multi-stage `Dockerfile`.
   - **Verification:** `bun install --frozen-lockfile`, `bun run typecheck` (`tsc --noEmit`),
     `bun run lint` (`biome check src/ tests/`), and a passing smoke test via `bun test`
     (or configured `pnpm` + Vitest/`node:test` equivalents on Node targets).
2. **Slice 2 — First Vertical Capability + Adapter (if requested in the same effort):**
   - **Guides:** `typescript-architecture-guide`, `typescript-style-guide`
   - **Scope:** Implement the initial `src/lib/<capability>/` package (`index.ts` named
     re-exports + small focused modules), thin adapter (`src/cli/` or `src/api/`), single
     composition root (`bootstrap.ts`), and unit tests.

## 2. Building A CLI Application

Use when creating a new TypeScript CLI or adding major command surfaces.

1. **Slice 1 — Core Capability Package (`src/lib/<capability>/`):**
   - **Guides:** `typescript-style-guide`, `typescript-architecture-guide`
   - **Scope:** Pure, CLI-free domain models, business logic, typed `Error` subclasses with
     `{ cause }`, `index.ts` explicit named re-exports, and fast unit tests. Zero CLI parser
     imports or `process.exit()` calls inside `src/lib/`.
   - **Shared contract to pin:** Exported capability functions/types, Zod v4 boundary
     schemas, and domain error classes.
2. **Slice 2 — Thin CLI Adapter (`src/cli/`) + Packaging/Binary Surface:**
   - **Guides:** `typescript-architecture-guide`, `typescript-style-guide` (swap in
     `typescript-tooling-guide` when configuring `bin` entries or `bun build --compile`)
   - **Scope:** Thin `cleye` / `node:util` `parseArgs` / `commander` adapter (≤ ~80–120
     lines per command file) exporting unit-testable `run*()` guarded by
     `if (import.meta.main)`, pure JSON `stdout` vs. `stderr` diagnostics, `process.exitCode`
     mapping, `EPIPE` handling, `NO_COLOR`/independent `isTTY`, 4-tier config precedence,
     and subprocess CLI integration tests.
   - **Verification:** Unit + subprocess CLI tests, `tsc --noEmit`, Biome/ESLint, and
     `bun run <cli> --help` (exits 0).

## 3. Building A Web Service, API, Or Background Worker (With Docker)

Use when standing up or extending a Hono/`Bun.serve` or Fastify v5 service, PostgreSQL
layer, BullMQ worker, or containerized deployment.

1. **Slice 1 — Service Foundation, Config, Persistence, And Migrations:**
   - **Guides:** `typescript-architecture-guide`, `typescript-tooling-guide`
   - **Scope:** Fail-fast Zod v4 env config module, PostgreSQL pool (`postgres` on Bun or
     `pg.Pool` on Node) + Drizzle ORM schema, `drizzle-kit generate` initial SQL migration
     committed to Git + programmatic `migrate()` entrypoint, and Pino + OpenTelemetry
     observability bootstrap (synchronous Pino `mixin()` for trace/request correlation).
2. **Slice 2 — Domain Capability, Repository, And Unit Of Work (`src/lib/<capability>/`):**
   - **Guides:** `typescript-style-guide`, `typescript-architecture-guide`
   - **Scope:** Pure domain models, port interfaces for repositories/gateways, service use
     cases, concrete Drizzle repository adapter, and fast unit tests using verified
     in-memory fakes.
3. **Slice 3 — Thin HTTP / Worker Adapter And Composition Root:**
   - **Guides:** `typescript-architecture-guide`, `typescript-style-guide`
   - **Scope:** Hono on `Bun.serve` (`development: false`, `idleTimeout`, `server.stop()`
     drain before DB pool teardown, Zod/Standard Schema validation, `HTTPException`/
     `app.onError`) or Fastify v5 (encapsulated plugins, `fastify-plugin`, split type
     providers, `preClose`/`onClose`, LB keep-alive timeouts), RFC 9457 errors, `/healthz`
     & `/readyz`, or BullMQ worker (`maxRetriesPerRequest: null`, `jobId` idempotency,
     stalled-job listener, bounded `worker.close()` on `SIGTERM`).
4. **Slice 4 — Integration Test Harness And Production Docker Build:**
   - **Guides:** `typescript-testing-guide`, `typescript-architecture-guide`
   - **Scope:** Testcontainers `@testcontainers/postgresql` + isolated per-worker DB/schema
     or rollback + MSW v2 (`onUnhandledRequest: 'error'`) + in-process `app.request()` /
     `app.inject()` integration tests, plus multi-stage `oven/bun:1-slim` / `1-distroless`
     (or `node:22-slim`/`24-slim` + `dumb-init`) non-root `Dockerfile` and build smoke test.

## 4. Adding Or Modifying Functionality (Feature, Bugfix, Refactor)

Use for routine feature work, defect fixes, or structural refactors in an existing repo.

- **Default to one cohesive vertical slice** when changes stay within 1–4 related files
  under one capability and share one verification suite:
  - **Guides:** `typescript-style-guide` (add `typescript-architecture-guide` only when
    introducing a new capability boundary, adapter seam, async/DB/security pattern, or
    public API change).
  - **Scope:** Modify TypeScript production code + coupled unit/regression tests
    (reproducing the defect first on bugfixes), preserving public types and runtime exports.
  - **Verification:** Targeted test run, `tsc --noEmit`, and configured linter/formatter.
- **Split along natural TypeScript seams** when a feature spans multiple layers (e.g., new
  Drizzle migration + new `src/lib/<capability>/` + new API/CLI surface):
  1. Lock shared contracts (interfaces, discriminated unions, Zod boundary schemas, domain
     errors, SQL migration).
  2. Implement `src/lib/<capability>/` + unit tests first.
  3. Wire thin adapters (`src/cli/` / `src/api/` / `src/workers/`) + integration tests
     second.

## 5. Architecting Or Expanding A Test Suite

Use when building a test harness, eliminating flakiness, adding Testcontainers/`fast-check`/
contract/StrykerJS tests, or raising coverage.

1. **Slice 1 — Test Infrastructure, Isolation Harness, And Coverage Config:**
   - **Guides:** `typescript-testing-guide`, `typescript-tooling-guide` (if editing
     `bunfig.toml` / `vitest.config.ts` / `package.json` scripts)
   - **Scope:** `tests/{unit,integration,contract}/` layout, factory builders, `withTempDir`
     helpers, runner isolation (`bun test` `preload`/DI, Vitest v3–4 `projects` + `threads`/
     `forks` + `maxWorkers`, or `node --test --test-isolation=process`), Testcontainers +
     MSW v2 seams, and coverage threshold configuration.
2. **Slice 2 — Suite Authoring (Unit, Property, Contract, Integration, Type Tests):**
   - **Guides:** `typescript-testing-guide`, `typescript-style-guide`
   - **Scope:** Verified fakes, `fast-check` property suites, wire/OpenAPI contract tests,
     `.test-d.ts` type assertions, and behavior-focused test modules.

## 6. Managing Dependencies, Quality Tooling, Or CI Gates

Use for library selection, lockfile/manager upgrades, strict `tsconfig` or Biome/ESLint
tightening, or CI hardening. Always separate baseline linter/typecheck tightening from
unrelated feature diffs so reviews stay clean.

- **Guides:** `typescript-tooling-guide` (add `typescript-style-guide` only when also
  remediating TypeScript source for newly enabled compiler or lint rules).
- **Sequencing rule:** Update `package.json` + lockfile (`bun.lock` / `pnpm-lock.yaml`)
  and confirm frozen install + security audit + full test suite pass **before** dependent
  feature slices consume the new dependency.

## 7. Packaging And Distributing An npm Library

Use when preparing a reusable TypeScript package for npm or internal registry consumers.

1. **Slice 1 — Package Surface, `exports` Map, And Build Pipeline:**
   - **Guides:** `typescript-tooling-guide`, `typescript-architecture-guide`
   - **Scope:** Clean `src/index.ts` facade over `src/lib/<capability>/`, `tsconfig.json`
     with `isolatedDeclarations: true` + `declarationMap: true`, `package.json` `exports`
     (`types` condition first, `import` before `require`, `"default"` fallback), `files`
     allowlist, `sideEffects: false`, and `tsdown` (or `tsc`) emit generating matched
     `.mjs`/`.d.mts` (and `.cjs`/`.d.cts` only if dual-publishing).
2. **Slice 2 — Pack Verification, Clean Consumer Smoke Test, And OIDC Release Pipeline:**
   - **Guides:** `typescript-tooling-guide`
   - **Scope:** Inspect packed `.tgz` archive (`bun pm pack` / `npm pack` — noting
     `prepack` scripts still execute unless `--ignore-scripts`), run `publint` and
     `attw --pack .`, install the tarball into a fresh temp consumer directory outside the
     workspace and verify runtime imports + `tsc --noEmit` across target module-resolution
     modes, and configure Changesets + npm OIDC Trusted Publishing CI.
