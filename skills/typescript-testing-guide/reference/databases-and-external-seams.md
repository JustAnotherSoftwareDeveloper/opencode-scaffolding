# Databases And External Seams

Test persistence, migrations, HTTP routes, and third-party APIs against real hermetic
boundaries rather than mocking SQL drivers or HTTP libraries.

## PostgreSQL Integration Testing With Testcontainers

Spin up **one** real PostgreSQL container per test run (never one container per test file,
which saturates Docker CPU/memory), run committed Drizzle SQL migrations once, and
isolate parallel test files cleanly:

### Single Container Via Vitest `globalSetup` + `provide`/`inject`

```ts
// tests/integration/global-setup.ts
import { PostgreSqlContainer, type StartedPostgreSqlContainer } from "@testcontainers/postgresql";
import type { TestProject } from "vitest/node";

let container: StartedPostgreSqlContainer | undefined;

export async function setup(project: TestProject): Promise<void> {
  container = await new PostgreSqlContainer("postgres:16-alpine")
    .withStartupTimeout(120_000)
    .start();
  project.provide("postgresUri", container.getConnectionUri());
}

export async function teardown(): Promise<void> {
  await container?.stop();
}
```

*(Under `bun test`, manage the single shared container in a `beforeAll`/`afterAll`
integration harness or `bunfig.toml` preload for the `tests/integration/` project;
Testcontainers' **Ryuk** reaper automatically cleans up containers even if the runner
crashes abruptly.)*

### Parallel Worker Database Isolation

When parallel test files share one PostgreSQL container, prevent cross-test data races
using one of two deterministic strategies:

1. **Per-file isolated schema or database (Recommended for parallel runs):** Create a
   unique schema/database per worker file (keyed by random suffix / worker ID), run
   `migrate(db, { migrationsFolder: "./drizzle" })` into it, and `DROP SCHEMA ... CASCADE`
   in `afterAll`. This supports code that opens nested transactions or multiple pooled
   connections.
2. **Per-test `TRUNCATE ... RESTART IDENTITY CASCADE` with serial execution
   (`maxWorkers: 1`):** Simplest when integration tests invoke full HTTP endpoints across
   pooled connections and runtime stays fast.
   *(Note: wrapping each test in `BEGIN`/`ROLLBACK` breaks if production code executes
   multiple pooled connections or commits its own transactions.)*

### Drizzle Migration Round-Trip Verification

Always include one integration test that runs `migrate(db, { migrationsFolder: "./drizzle" })`
against a blank Testcontainers database and exercises critical queries — catching missing
indexes, broken constraints, or ungenerated SQL deltas before production.

## Outbound HTTP Seams With MSW v2

Use **Mock Service Worker v2** (`msw/node`) to intercept outbound `fetch` / `undici`
requests at the network boundary without mocking internal HTTP client methods:

```ts
// tests/integration/msw-setup.ts
import { afterAll, afterEach, beforeAll } from "bun:test"; // or "vitest"
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";

export const mswServer = setupServer(
  http.get("https://payments.example.com/v1/health", () =>
    HttpResponse.json({ status: "ok" }),
  ),
);

beforeAll(() => {
  // Always fail fast on unexpected outbound calls — never silently hit the real internet
  mswServer.listen({ onUnhandledRequest: "error" });
});

afterEach(() => {
  // Mandatory: wipe per-test server.use() overrides to prevent order-dependent flakiness
  mswServer.resetHandlers();
});

afterAll(() => {
  mswServer.close();
});
```

Override baseline handlers locally inside individual tests via `mswServer.use(...)` to
verify `429`/`503` retries, timeouts, and malformed JSON responses.

## In-Process HTTP Route Integration Tests

Avoid binding real TCP ports when testing HTTP routing, Zod validation, middleware, and
error handlers:

- **Hono:** Call `const res = await app.request("/v1/orders", { method: "POST", headers:
  { "content-type": "application/json" }, body: JSON.stringify(payload) })` directly in
  memory.
- **Fastify v5:** Call `const res = await fastify.inject({ method: "POST", url:
  "/v1/orders", payload })` directly (remembering `await fastify.close()` in `afterAll`).
