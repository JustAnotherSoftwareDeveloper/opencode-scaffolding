# Fixtures, Factories, And Isolation

Keep tests completely order-independent and parallel-safe by using explicit factory
builders, scoped teardown helpers, and runner-appropriate process/module isolation.

## Typed Factory Builders Over Shared Mutable Fixtures

Never import a shared mutable `sampleOrder` object across tests — mutating it in one test
silently corrupts subsequent tests. Write pure factory functions returning fresh immutable
instances with typed partial overrides:

```ts
// tests/factories/invoice.ts
import type { Invoice } from "../../src/lib/billing/index.ts";

let seq = 0;

export function buildInvoice(overrides: Partial<Invoice> = {}): Invoice {
  seq += 1;
  return {
    id: `inv_${seq}`,
    customerId: "cust_1",
    currency: "USD",
    totalCents: 2500,
    status: "pending",
    ...overrides,
  };
}
```

## Ephemeral Filesystem Isolation (`withTempDir`)

Use a per-test `try/finally` helper instead of shared `beforeAll`/`afterAll` directories
so failing assertions never leak temp folders and parallel tests never collide:

```ts
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

export async function withTempDir<T>(fn: (dir: string) => Promise<T> | T): Promise<T> {
  const dir = mkdtempSync(join(tmpdir(), "ts-test-"));
  try {
    return await fn(dir);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}
```

## Runner Isolation Mechanics And Sharp Edges

### Bun (`bun test`)

- **Shared process & global module cache by default:** `bun test` executes test files
  rapidly inside a shared process/registry unless isolated.
- **`mock.module()` is NOT hoisted and leaks globally:** Calling `mock.module()` inside a
  test file runs *after* static top-level imports have already evaluated and permanently
  replaces that module across later test files.
  - **Best practice:** Prefer dependency injection (port interfaces + `CliIo`) or
    `spyOn()` + `afterEach(() => mock.restore())`.
  - Only when a process-wide module replacement is genuinely required, place it in a
    `preload` script configured under `[test] preload = ["./tests/preload.ts"]` in
    `bunfig.toml`.

### Vitest v3/v4 (`threads` vs. `forks`)

- **`pool: "threads"` (default):** Lightweight `worker_threads` — fast for pure TS suites.
- **`pool: "forks"`:** Independent child processes (`node:child_process`) — use when native
  addons, `process.chdir()`, or leaky global singletons require strict OS-process
  isolation.
- **Vitest v4 config change:** Deprecated `poolOptions.threads.singleThread: true` is
  replaced by top-level `maxWorkers: 1` (or `fileParallelism: false`).

### Node.js Native Runner (`node:test`)

- Default `--test-isolation=process` runs each test file in its own child process for full
  isolation; enable `{ concurrency: true }` inside a `describe` block *only* for
  stateless unit tests that share no mutable DB/file state.

## Deterministic Clocks And Fake Timers

- **Best option (zero runner quirks):** Inject a narrow `Clock` port (`{ now(): Date }`)
  into `src/lib/` services so unit tests pass a deterministic fixed clock directly.
- **When testing `setTimeout`/`setInterval` retries or debouncing:**
  - **Vitest:** Use `vi.useFakeTimers()` and always call `vi.useRealTimers()` in
    `afterEach`. **Critical deadlock trap:** Never fake `nextTick` when running under
    `pool: "forks"` — Node's child-process IPC depends on `process.nextTick`, causing
    workers to hang!
  - **`node:test`:** Use `t.mock.timers.enable({ apis: ["setTimeout", "Date"] })`,
    `t.mock.timers.tick(ms)`, and `t.mock.timers.reset()`.
  - **`bun test`:** Use `setSystemTime(new Date("2026-01-01T00:00:00Z"))` and reset via
    `setSystemTime()` in `afterEach`.

## Low-Churn Snapshot Testing

Reserve snapshots strictly for deterministic, small serialized formats (CLI help text,
generated SQL/Markdown ASTs, error payload shapes). Never snapshot huge DOM trees,
timestamps, or volatile object dumps that encourage blind `--update` clicks.
