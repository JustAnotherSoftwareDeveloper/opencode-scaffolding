# Async And Logging Idioms

Keep asynchronous control flow leak-free and backpressure-aware, emit structured logs that
stay machine-parseable, and write TSDoc comments that state contracts rather than
restating TypeScript syntax.

## Code-Level Async Hygiene

- **Never leave floating or misused promises:** Every promise must be `await`ed, returned,
  chained with `.catch()`, or explicitly detached via `void` with an attached error
  handler. Never pass an `async` callback to `Array.prototype.forEach` or an API expecting
  `() => void` — use `for...of` for sequential work or `Promise.all` / bounded concurrency
  for parallel work.
- **Avoid unbounded `Promise.all()` over large collections:** Firing 10,000 concurrent
  HTTP or DB calls exhausts file descriptors and connection pools. Bound concurrency with
  a semaphore/worker pool (e.g., `p-limit`) and propagate an `AbortSignal`.
- **Choose `Promise.allSettled()` when partial results or cleanup matter:** `Promise.all()`
  rejects immediately on the first failure while leaving sibling promises running in the
  background (potentially causing unhandled rejections or orphaned I/O). Cancel sibling
  work with a shared `AbortController` or wait for settlement via `Promise.allSettled()`.
- **`Promise.race()` does not cancel losing promises:** A losing timeout or fetch keeps
  its timer ref and socket open until it settles:

```ts
// Bad: timer keeps event loop alive or leaks socket on loss
const res = await Promise.race([fetch(url), sleep(5000).then(() => { throw new Error("timeout"); })]);

// Good: AbortSignal.timeout cancels the underlying request and cleans up
const res = await fetch(url, { signal: AbortSignal.timeout(5000) });
```

- **Respect `Writable.write()` backpressure:** When writing large streams manually, check
  the boolean return value of `stream.write(chunk)`. When it returns `false`, wait for the
  `'drain'` event before writing more chunks, or delegate to `stream/promises` `pipeline()`.
- **Do not use `return await` accidentally — know when it matters:** Inside a `try/catch`
  or `using` block, `return await fn()` is **required** so rejections are caught locally
  (and preserves async stack frames in V8/JSC).

## Structured Logging Idioms (Pino)

- **Never use `console.log()` in production libraries or services:** `console.log` writes
  unstructured text to `stdout`, corrupts CLI JSON output, and bypasses log levels and
  redaction. Accept an injected `Logger` interface in `src/lib/` or log at adapter
  boundaries.
- **Pass structured fields first, static message second:** Pino merges the first object
  argument directly into JSON and indexes cleanly in log aggregators; string interpolation
  destroys queryability:

```ts
// Good: static message + structured fields (safe, searchable, zero format churn)
log.info({ orderId: order.id, amountCents: order.amountCents }, "order created");

// Good: pass Error under `err` so Pino serializes message, stack, code, and cause
log.error({ err, orderId: order.id }, "failed to charge order");

// Bad: interpolated string loses structured fields and risks leaking raw objects
log.info(`Created order ${order.id} for ${JSON.stringify(order)}`);
```

- **Never log secrets, tokens, Authorization headers, or raw PII:** Log opaque IDs
  (`userId`, `requestId`, `orderId`) and configure Pino `redact` at the logger root.
- **Avoid redundant try-log-rethrow:** Catch and log an error **once** at the boundary
  that handles it (HTTP error handler, worker job failure hook, CLI entrypoint), not at
  every intermediate layer.

## Contract-First TSDoc Comments

- Document **public exported functions, classes, and interfaces** in `src/lib/` facades
  with concise TSDoc focusing on invariants, edge cases, units, and thrown domain errors.
- **Never repeat TypeScript types in JSDoc (`@param {string} id`):** Types live in the
  TypeScript signature; duplicate type tags drift immediately.
- Explain **why** for non-obvious workarounds (e.g., PgBouncer transaction-mode limits,
  Bun `--` argv behavior, RFC edge cases), never **what** obvious code does.

```ts
/**
 * Reserves inventory for an order using an idempotent key.
 *
 * Throws `InsufficientStockError` if any line item lacks available units.
 * Safe to retry with the same `idempotencyKey`; duplicate calls return the
 * original reservation without decrementing stock twice.
 */
export async function reserveInventory(
  input: ReserveInventoryInput,
  signal?: AbortSignal,
): Promise<InventoryReservation> { ... }
```
