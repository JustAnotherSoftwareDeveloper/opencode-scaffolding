# Errors And Resource Safety

Make failure modes explicit, preserve causal chains, and ensure file handles, locks,
streams, and aborted operations never corrupt state or leak resources.

## Domain Error Hierarchies With ES2022 `{ cause }`

Define a small, structured error hierarchy per capability extending `Error` with a stable
machine-readable `code`, `this.name`, and `{ cause }` forwarding so adapters map domain
failures cleanly to HTTP status codes or CLI exit codes:

```ts
export class BillingError extends Error {
  readonly code: string;

  constructor(code: string, message: string, options?: ErrorOptions) {
    super(message, options);
    this.name = new.target.name;
    this.code = code;
  }
}

export class InvoiceNotFoundError extends BillingError {
  readonly invoiceId: string;

  constructor(invoiceId: string, options?: ErrorOptions) {
    super("INVOICE_NOT_FOUND", `Invoice ${invoiceId} was not found`, options);
    this.invoiceId = invoiceId;
  }
}
```

- **Always forward `{ cause: err }` when wrapping lower-level exceptions** so Pino and
  Node/Bun stack formatters preserve the root driver/network error.
- **Narrow `catch (err: unknown)` explicitly:** Never assume a caught value is an `Error`
  instance (JavaScript permits throwing strings or plain objects):

```ts
try {
  await chargeCard(order);
} catch (err: unknown) {
  if (err instanceof BillingError) {
    throw err;
  }
  const message = err instanceof Error ? err.message : String(err);
  throw new BillingError("PAYMENT_GATEWAY_FAILURE", `Gateway failed: ${message}`, {
    cause: err,
  });
}
```

## Exceptions vs. Typed Result Unions

- **Use thrown `Error` subclasses** for unexpected infrastructure failures, invariant
  violations, and adapter boundaries where centralized error middleware (Hono `app.onError`,
  Fastify `setErrorHandler`, CLI `run*()`) translates failures cleanly.
- **Use discriminated Result unions** (`{ ok: true; value: T } | { ok: false; error: E }`)
  for high-frequency, expected domain outcomes (validation failures, parse errors, business
  declines) where the caller must handle every failure branch explicitly at compile time.
- **Pick one convention per boundary** — never mix throwing and returning `{ ok: false }`
  for the same failure condition inside one function.

## Resource Safety: `using`, `try/finally`, And Atomic Files

- **Use Explicit Resource Management (`using` / `await using`)** where the runtime and
  `target` support `Symbol.dispose` / `Symbol.asyncDispose` (TypeScript 5.2+, Bun,
  Node 24+), or `try { ... } finally { ... }` everywhere else to guarantee cleanup even on
  early return or throw:

```ts
class TempDirHandle implements Disposable {
  readonly path: string;
  constructor(path: string) {
    this.path = path;
  }
  [Symbol.dispose](): void {
    rmSync(this.path, { recursive: true, force: true });
  }
}
```

- **Never rely on `fsPromises.writeFile()` for atomic durability:** `writeFile()` truncates
  and writes in place; a crash or `AbortSignal` mid-write leaves a truncated or partial
  file. For config/state files, write to a sibling temporary file in the same directory
  and atomically swap via `rename(tmpPath, targetPath)`, removing `tmpPath` in `catch`.
- **Use `node:stream/promises` `pipeline()`, not bare `.pipe()` or `finished()`:**
  `stream.pipeline(src, transform, dst, { signal })` propagates backpressure, destroys all
  participating streams on error or abort, and rejects cleanly. `stream.finished()` only
  observes completion — it does not tear down upstream streams on failure.

## `AbortSignal` Is A Cancellation Request, Not A Rollback

- Pass `signal?: AbortSignal` through I/O functions and compose deadlines with
  `AbortSignal.timeout(ms)` and `AbortSignal.any([callerSignal, AbortSignal.timeout(ms)])`.
- Check `signal?.throwIfAborted()` before starting non-idempotent side effects.
- Remember that aborting a `fetch()`, DB query, or `writeFile()` cancels the local wait
  and signals cancellation, **not** an atomic rollback of remote side effects that already
  committed before the signal arrived. Pair timeouts with idempotency keys on writes.
