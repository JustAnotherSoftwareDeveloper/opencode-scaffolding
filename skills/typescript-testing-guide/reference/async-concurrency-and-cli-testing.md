# Async, Concurrency, And CLI Testing

Test cancellation, timeouts, backpressure, concurrent safety, and real subprocess CLI
contracts deterministically without flaky wall-clock sleeps.

## Testing Cancellation (`AbortSignal`) And Timeouts

- **Inject pre-aborted or controller-driven signals directly:** Verify that I/O functions
  honor `AbortSignal` without waiting on real multi-second timeouts:

```ts
import { describe, expect, test } from "bun:test";

describe("syncInvoices", () => {
  test("aborts cleanly when caller signal cancels before start", async () => {
    const controller = new AbortController();
    controller.abort(new Error("user cancelled"));

    await expect(syncInvoices(fakeRepo, { signal: controller.signal })).rejects.toThrow(
      "user cancelled",
    );
    expect(fakeRepo.writes).toHaveLength(0);
  });
});
```

- **Verify resource cleanup on error and abort:** Assert that file descriptors, locks,
  in-progress flags, and temp files are released when a stream errors mid-pipeline or an
  upstream rejects.
- **Test idempotency under concurrent races:** Launch overlapping calls via
  `Promise.all([service.charge(req), service.charge(req)])` against a real Testcontainers
  DB (or transactional fake) to verify unique constraints and idempotency keys prevent
  double-execution.

## Parallel Worker Isolation (Ports, Paths, And Env)

- **Never hardcode listening ports in tests:** When a test truly requires a real socket
  (e.g., WebSockets, `Bun.serve` shutdown drain, keep-alive testing), bind to port `0`
  (`Bun.serve({ port: 0, ... })` / `server.listen(0)`) and read the assigned ephemeral
  `server.port` / `address().port`.
- **Never mutate global `process.env` across parallel tests without isolation:** Prefer
  passing `AppConfig` objects directly into `createAppContainer(config)`. If testing the
  env-parser module itself, pass an explicit `env: Record<string, string | undefined>`
  record argument (`parseConfig({ PORT: "8080", DATABASE_URL: "..." })`) instead of
  mutating `process.env`.

## Subprocess CLI Integration Testing

Pair fast in-process unit tests on exported `run*()` functions with real subprocess tests
covering argument forwarding, `stdout` vs. `stderr` separation, exit codes, `NO_COLOR`,
and `EPIPE`:

```ts
import { describe, expect, test } from "bun:test";
import { join } from "node:path";

const cliPath = join(import.meta.dir, "../../src/cli/reconcile.ts");

function runCli(args: string[], envOverrides: Record<string, string> = {}) {
  return Bun.spawnSync(["bun", "run", cliPath, ...(args.length > 0 ? ["--", ...args] : [])], {
    env: { ...process.env, NO_COLOR: "1", ...envOverrides },
  });
}

describe("reconcile CLI", () => {
  test("emits valid JSON to stdout and diagnostics only to stderr", () => {
    const res = runCli(["--format", "json"]);
    expect(res.exitCode).toBe(0);
    expect(() => JSON.parse(res.stdout.toString("utf8"))).not.toThrow();
  });

  test("returns exit code 2 and empty stdout on invalid flags", () => {
    const res = runCli(["--unknown-flag"]);
    expect(res.exitCode).toBe(2);
    expect(res.stdout.toString("utf8")).toBe("");
    expect(res.stderr.toString("utf8")).toContain("Error:");
  });
});
```

- **Node.js equivalent:** Use `spawnSync(process.execPath, [cliPath, ...args], { encoding: "utf8" })`
  from `node:child_process`.
- **Test `EPIPE` handling on streaming CLIs:** Spawn the CLI piped to a reader that closes
  after reading the first chunk and verify it exits cleanly with `0` and zero unhandled
  stack trace on `stderr`.
