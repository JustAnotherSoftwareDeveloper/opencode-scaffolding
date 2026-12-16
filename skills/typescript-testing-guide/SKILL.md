---
name: typescript-testing-guide
description: "Use as passive guidance for enterprise TypeScript test suite architecture on Bun and Node.js: test layers and verified fakes, bun test / Vitest v3-4 / node:test isolation, Testcontainers + MSW v2 + in-process HTTP seams, async/CLI testing, fast-check/contract/StrykerJS mutation testing, and coverage engines."
selection:
  role: reference
  tags:
    actions: [architect TypeScript tests, design bun test suite, design Vitest suite, configure integration tests, configure coverage]
    inputs: [TypeScript test suite, integration test requirements, coverage config]
    outputs: [enterprise TypeScript test architecture guidance]
    topics: [bun test, Vitest, node:test, Testcontainers, MSW v2, fast-check, StrykerJS, coverage]
    environments: [TypeScript application, Bun project, Node.js project, npm library, scripts/node]
    constraints: [passive reference, TypeScript-only scope, preserve existing suite conventions unless migrating]
  use_when:
    - "architecting a TypeScript test suite, integration/async/parallel harness, property/contract/mutation tests, or coverage"
  not_for:
    - "code-level assertion, error-check, or single-test craft (use typescript-style-guide)"
    - "Bun, pnpm, tsconfig, Biome, ESLint, or npm build tooling (use typescript-tooling-guide)"
    - "high-level production service, CLI, database, or Docker architecture (use typescript-architecture-guide)"
  supports: [enterprise-typescript-writer, skill-script-node-writer]
class: documentation
---

# Enterprise TypeScript Testing Architecture Guide

Passive architectural reference for designing fast, deterministic, scalable TypeScript
test suites across **Bun (`bun test`)**, **Vitest v3/v4**, and **Node.js (`node:test`)**
covering unit, integration, contract, property-based, mutation, and type-level layers.

For code-level test craft (AAA readability, narrow error/rejection assertions, `spyOn`
cleanup, avoiding `mock.module()`, table-driven cases), load `typescript-style-guide`
and consult `typescript-style-guide -> reference/testing-best-practices.md`.

## Reference Files

- [Test Architecture And Layers](reference/test-architecture-and-layers.md) — Test
  pyramid/trophy (`tests/{unit,integration,contract,e2e}`), verified in-memory fakes vs.
  real boundaries, choosing `bun test` (greenfield Bun default) vs. Vitest v3/v4
  (`projects` replacing `vitest.workspace.ts`) vs. `node:test`, and runner discovery traps.
- [Fixtures, Factories, And Isolation](reference/fixtures-factories-and-isolation.md) —
  Typed factory builders, `withTempDir` `try/finally` hygiene, teardown safety, runner
  isolation (`bun test` global module cache & `bunfig.toml` `preload`, Vitest `threads`
  vs. `forks` + `maxWorkers`, `node --test --test-isolation=process`), fake timers
  (`vi.useFakeTimers` + `forks`/`nextTick` deadlock trap, `t.mock.timers`), and snapshots.
- [Databases And External Seams](reference/databases-and-external-seams.md) — Hermetic
  boundary testing with Testcontainers Node (`@testcontainers/postgresql` single container
  + per-worker schema/DB isolation or rollback, Vitest `globalSetup` `provide`/`inject`,
  Ryuk cleanup), Drizzle migration tests, MSW v2 (`setupServer`, `onUnhandledRequest:
  'error'`, `afterEach` `resetHandlers`), and in-process HTTP tests (`app.request()` /
  `app.inject()`).
- [Async, Concurrency, And CLI Testing](reference/async-concurrency-and-cli-testing.md) —
  Testing `AbortSignal` cancellation, timeouts, stream backpressure, parallel worker
  isolation (ephemeral `:0` ports, worker-scoped DB/temp dirs), and subprocess CLI
  integration tests (`Bun.spawnSync`/`spawnSync`, stdout/stderr/exitCode/`NO_COLOR`/`EPIPE`).
- [Property, Contract, And Mutation Testing](reference/property-contract-and-mutation-testing.md) —
  Property-based testing with `fast-check` (`fc.assert`, `fc.property`, `@fast-check/vitest`,
  shrinking, seed replay), API/wire contract testing (OpenAPI/Zod/Standard Schema, PactJS),
  and incremental StrykerJS mutation testing (`incremental: true`, Vitest `related: true`,
  `typescript-checker`).
- [Coverage And CI Verification](reference/coverage-and-ci-verification.md) — Coverage
  engines and denominator traps: Bun JSC native coverage (`bunfig.toml` per-file
  `coverageThreshold`, `coverageIgnoreSourcemaps`), Vitest v3.2+/v4 `@vitest/coverage-v8`
  AST-aware remapping vs. Istanbul, `node --test --experimental-test-coverage` exclude
  traps, diff-coverage ratcheting, `.test-d.ts` type suites, and CI matrices.
