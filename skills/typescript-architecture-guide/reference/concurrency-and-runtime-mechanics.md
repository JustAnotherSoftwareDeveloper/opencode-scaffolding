# Concurrency And Runtime Mechanics

Understand how Bun and Node.js 22/24 LTS execute TypeScript, schedule async work, isolate
CPU tasks, propagate async context, and resolve ESM/CJS boundaries.

## Runtime vs. Package Manager Separation

Never conflate the package manager with the executing runtime:

- A repository with `bun.lock` may still run production code on Node.js 22/24 LTS
  (`"start": "node dist/server.js"`).
- Always verify both the **installed runtime binary** (`bun --version` / `node -v`) and
  the **actual invocation command** (`package.json` scripts, `Dockerfile` `ENTRYPOINT`,
  CI workflow) before assuming Bun-only APIs (`Bun.serve`, `Bun.file`, `Bun.sql`) or
  Node-only flags (`--permission`, `--import`) are available.

## TypeScript Execution: Bun Native vs. Node 22/24 Type Stripping vs. Bundled Emit

- **Bun native execution (`bun run src/server.ts`):** Transpiles TypeScript on the fly via
  Bun's native bundler/loader. Does **not** perform static type checking — always run
  `tsc --noEmit` in CI and local gates.
- **Node.js 22/24 LTS native type stripping (`node src/server.ts`):** Enabled by default
  in Node 24 LTS (and Node 22.18+). Erases erasable TypeScript syntax into whitespace
  without AST downleveling:
  - Performs **zero type checking** and completely **ignores `tsconfig.json`** (`paths`,
    `baseUrl`, `target`, `jsx` are not applied).
  - Rejects `.tsx` and non-erasable syntax (`enum`, parameter properties, runtime
    `namespace`, `import =` / `export =`). Enforce `erasableSyntaxOnly: true` and
    `verbatimModuleSyntax: true` in `tsconfig.json` so `tsc --noEmit` catches violations
    before runtime.
  - Requires explicit relative file extensions (`.ts` for native execution; `.js` for
    `tsc`-compiled output).
- **Compiled/bundled output (`tsdown` / `bun build` / `tsc`):** Required for published
  npm libraries (never publish raw `.ts` as a general npm library entry) and for Node
  deployments that use JSX, path aliases, or older LTS targets.

## Event-Loop Health And CPU Offloading

JavaScript runs application logic on a single main event-loop thread. Any synchronous
computation taking > 10–50 ms (large JSON parsing, password hashing, PDF/image work,
catastrophic regexes, tight loops) stalls every concurrent HTTP request, health check,
and BullMQ lock renewal.

- **Measure event-loop lag in production:** Use `monitorEventLoopDelay({ resolution: 20 })`
  from `node:perf_hooks` to export p99 event-loop lag metrics and alert when lag exceeds
  budget (e.g., > 50 ms).
- **Offload CPU-bound work off the main thread:**
  - On **Bun:** Use standard Web `Worker` (`new Worker(new URL("./cpu-worker.ts", import.meta.url))`)
    or Bun's `worker_threads` compatibility layer, transferring large `ArrayBuffer`s to
    avoid copy overhead.
  - On **Node.js:** Use a bounded `worker_threads` pool (e.g., `piscina`) sized to CPU
    quota (`os.availableParallelism()`), never spawning unbounded workers per request.

## `AsyncLocalStorage` Mechanics (Bun vs. Node.js 24)

Use `AsyncLocalStorage` from `node:async_hooks` to propagate request/correlation context
(`requestId`, `tenantId`) cleanly without parameter drilling:

- **Node.js 24 LTS:** Uses `AsyncContextFrame` by default, dramatically cutting async
  context propagation overhead compared to older Node versions.
- **Bun caveats:**
  - Keep stored objects tiny (scalar IDs only); Bun's context cloning across nested
    `.run()` calls adds GC overhead if large request objects are stored.
  - Keep critical modules statically imported; dynamic `import()` inside `.run()` can
    detach context during module evaluation.
- **Both runtimes:** `AsyncLocalStorage` **never crosses worker/thread boundaries**.
  Explicitly serialize `requestId` and W3C `traceparent` in worker messages and re-enter
  `.run()` inside the worker.

## ESM/CJS Interop And `node:diagnostics_channel`

- **Node 22.12+ `require(esm)`:** Synchronous ESM modules (without top-level `await`) can
  now be `require()`d in Node 22.12+ / 24 LTS, drastically reducing the need to dual-ship
  CJS in new libraries.
- **Dual-package hazard:** If a dependency graph loads both an ESM and CJS copy of the
  same package, singletons, `AsyncLocalStorage` instances, and `instanceof` checks split
  into two identities. Prefer pure ESM (`"type": "module"`) for modern packages; if dual
  publishing is required, keep stateful singletons isolated in one CJS/shared core.
- **`node:diagnostics_channel` throw trap:** Channel subscribers run **synchronously**
  inside `channel.publish()`. An uncaught throw in a subscriber propagates directly into
  the publisher's execution path unless wrapped inside the subscriber.
