# Test Architecture And Layers

Structure test suites around fast, isolated domain unit tests backed by real-boundary
integration and contract tests — and pick the test runner that matches your target
runtime.

## Test Layers And Directory Layout

Separate tests by execution cost and external dependencies so local iteration stays
sub-second while CI runs the full verification stack:

- **`tests/unit/<capability>/*.test.ts`:** Pure domain logic in `src/lib/` and exported
  `src/cli/` `run*()` adapters using verified in-memory fakes. Zero network, zero Docker,
  zero real filesystem state outside ephemeral temp dirs; runs in milliseconds.
- **`tests/integration/*.test.ts`:** Real boundary adapters — Drizzle repositories against
  Testcontainers PostgreSQL, HTTP routes via Hono `app.request()` / Fastify `app.inject()`,
  outbound HTTP clients intercepted by MSW v2, and subprocess CLI tests (`Bun.spawnSync`).
- **`tests/contract/*.test.ts`:** Wire-format schemas (Zod/OpenAPI/Standard Schema),
  consumer-driven contracts (PactJS), and shared port contract suites executed against
  **both** the in-memory fake and the real Drizzle/HTTP adapter.
- **`tests/e2e/*.test.ts`:** Thin smoke tests against the real built container or compiled
  binary covering critical end-to-end user journeys.

## Choosing A Test Runner (Bun-First + Node.js LTS)

- **`bun test` (Greenfield Bun default):** Zero-config Jest-compatible TypeScript runner
  with native JavaScriptCore coverage, `bunfig.toml` configuration, and sub-second
  execution. Best for Bun-first applications, services, and CLIs.
- **Vitest v3/v4 (Node.js LTS & cross-runtime enterprise default):** Fast TypeScript
  execution, first-class V8 AST-aware coverage (`@vitest/coverage-v8`), built-in type
  testing (`expectTypeOf` / `*.test-d.ts`), and unified **`projects`** configuration inside
  `vitest.config.ts` (replacing deprecated `vitest.workspace.ts`):

```ts
// vitest.config.ts
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    projects: [
      {
        test: {
          name: "unit",
          include: ["tests/unit/**/*.test.ts"],
          environment: "node",
        },
      },
      {
        test: {
          name: "integration",
          include: ["tests/integration/**/*.test.ts"],
          environment: "node",
          globalSetup: ["./tests/integration/global-setup.ts"],
        },
      },
    ],
  },
});
```

- **`node:test` (`node --test`, Node 22/24 LTS zero-dependency runner):** Native process
  isolation (`--test-isolation=process`), built-in `t.mock.timers`, and built-in coverage
  thresholds (`--experimental-test-coverage`). Ideal for zero-dependency Node libraries.
- **Jest 30 (brownfield only):** Preserve existing Jest suites unless migration is
  requested; do not introduce Jest on greenfield TypeScript projects.

## Discovery And Collection Traps (Silent Zero-Test Passes)

A test command exiting `0` does not prove your new test file ran:

- **`bun test <filter>` treats positional arguments as substring filters, NOT globs:**
  `bun test tests/unit/*.test.ts` works via shell expansion, whereas passing a quoted glob
  matches zero files unless it is a substring of the path. Keep `"test": "bun test"` in
  `package.json` for clean auto-discovery — never chain `&& bun test ...`.
- **`node --test` discovery nuances:** Default discovery matches `*.test.*` and `test-*.ts`
  but skips `.spec.ts` unless passed explicitly, and skips `.ts` files entirely if
  `--no-strip-types` is set.
- **Verify collected counts:** In CI and verification reports, confirm the runner reported
  the expected number of executed test files and cases (e.g., `passWithNoTests: false` in
  Vitest).
