# Async And Logging Idioms

Code-level patterns for writing safe `async`/`await` code and clean structured logs
without leaking secrets or burying failures. Docstring and comment conventions live in
[Docstrings And Comments](docstrings-and-comments.md). Logging pipeline configuration,
field schema, sampling, and processor chains live in
`python-architecture-guide -> reference/observability-and-logging.md`.

## Code-Level Async Discipline

- **Prefer `asyncio.TaskGroup` over `asyncio.gather()` or fire-and-forget `create_task()`:**
  `TaskGroup` enforces structured concurrency — if any child task raises, sibling tasks are
  cancelled automatically and no background task outlives the block. Never call
  `asyncio.create_task(coro())` without keeping a strong reference (CPython holds only a
  weak reference and can garbage-collect a running task mid-flight, losing exceptions).
- **Bound every external await with `asyncio.timeout()` (Python 3.11+):**

```python
import asyncio


async def fetch_with_deadline(client: httpx.AsyncClient, url: str) -> bytes:
    async with asyncio.timeout(5.0):
        response = await client.get(url)
        response.raise_for_status()
        return response.content
```

- **Catch `asyncio.CancelledError` only for cleanup and always re-raise:**
  `CancelledError` inherits from `BaseException` (not `Exception`). Swallowing it hangs
  shutdowns, breaks `asyncio.timeout()`, and corrupts `TaskGroup` cancellation counts:

```python
try:
    await stream_events(connection)
except asyncio.CancelledError:
    await connection.close()
    raise
```

- **Never call blocking I/O or heavy CPU work directly inside `async def`:** Calling
  synchronous `requests`, blocking file/DB drivers, or heavy parsing stalls the entire
  single-threaded event loop for every concurrent request. Offload unavoidable blocking
  calls with `await asyncio.to_thread(sync_fn, arg)` (which preserves `contextvars`) or a
  process pool for CPU-bound work.
- **Close async generators explicitly:** If a consumer breaks early out of an `async for`
  loop over an async generator holding resources (connections, cursors), wrap it in
  `contextlib.aclosing(gen)` so its `finally` cleanup runs deterministically instead of
  waiting for garbage collection on a closed loop.

## Code-Level Logging Hygiene

### Logger Acquisition

- **Module-scoped logger, never `print()`:** Obtain a logger at module scope with
  `logger = structlog.get_logger(__name__)`, which returns a lazy proxy assembled on first
  use — safe at import time. Never use `print()` for application diagnostics.
- **Bind after configuration, not at import time:** Do not call `new()`, `bind()`, or
  `logger.bind()` at module or class scope before structlog is configured — the result
  keeps structlog's defaults. For frequent calls, create a local bound logger inside the
  function or hot loop after configuration.
- **Libraries never configure root logging:** Reusable library packages only emit logs to
  their package logger and attach `logging.NullHandler()` at the package root — handler,
  formatter, and level configuration belong exclusively to the application composition
  root.

### Structured Events

- **Emit structured key-value events with stable snake_case event names, never formatted
  prose sentences.** The event string is the log aggregator's primary index key — use a
  consistent, searchable name that describes **what happened**, not the variable data:

```python
logger.info(
    "invoice_charged",
    invoice_id=str(invoice.id),
    amount_cents=invoice.amount_cents,
    currency=invoice.currency,
    customer_id=str(customer.id),
    payment_method=payment.method.value,
)
```

- **Event naming conventions:**
  - Use `snake_case` past-tense verbs for completed actions: `order_created`,
    `payment_authorized`, `connection_dropped`. Reserve present-participle names
    (`processing_item`) for in-progress events.
  - Use `_failed` suffix for error events: `charge_failed`, `lookup_failed`.
  - Keep event names stable across releases — changing `invoice_charged` to
    `invoice_processed` breaks every saved dashboard, alert, and query.
- **Bind shared context once, not on every call.** Use
  `structlog.contextvars.bind_contextvars()` at request/worker start to attach
  `request_id`, `tenant_id`, and `user_id`, and configure `merge_contextvars` as the first
  processor so every subsequent log line carries them. Call
  `structlog.contextvars.clear_contextvars()` at the start of each request or worker task
  so values never leak between units of work.
- **Contextvars do not cross every boundary automatically.** Sync/async hybrid
  (Starlette/FastAPI) context loss and worker-thread propagation, including the
  `get_contextvars()` re-bind pattern, are owned by
  `python-architecture-guide -> reference/observability-and-logging.md`.

### Log Levels

Use the standard Python levels deliberately. This file is the single level rubric; every
log call must justify its level:

- **`DEBUG`:** Internal state transitions, raw payloads, and detailed traces useful during
  local development or incident forensics. Disabled in production by default. Example:
  `logger.debug("parsed_config", section_count=12)`.
- **`INFO`:** Business-meaningful lifecycle events: request served, invoice created, batch
  completed, worker started or stopped. Aim for one canonical log line per unit of work.
  Example: `logger.info("order_fulfilled", order_id=order_id, elapsed_ms=142)`.
- **`WARNING`:** Recoverable anomalies that do not fail the operation but indicate a
  degraded or unexpected state: fallback path used, retry succeeded, deprecated API
  called, near-limit threshold crossed. Example:
  `logger.warning("primary_down_fallback_used", fallback_region="eu-west-2")`.
- **`ERROR`:** A specific operation failed while the application continues serving other
  work and the affected caller receives a failure. Example:
  `logger.exception("charge_failed", order_id=order_id, gateway="stripe")`.
- **`CRITICAL`:** The application or a critical subsystem cannot continue and needs
  immediate human attention: exhausted connection pools, unrecoverable startup failure,
  data corruption detected. Example:
  `logger.critical("database_unreachable", db_host=db_host, retries_exhausted=5)`.
- **`ERROR` vs. `WARNING` boundary:** If code in a handler decides *"this didn't work"*
  and returns a failure to its caller, log at `ERROR`. If code detects a problem but
  continues successfully via an alternate path, log at `WARNING`.
- **Raise or log, not both:** Report an error event by raising an exception; use
  `error`/`exception`/`critical` when suppressing an error without raising.
- **Never log and re-raise across layers ("log-and-throw spam").** Let domain exceptions
  bubble to the service/CLI/HTTP boundary and log once with `exc_info=True` (or
  `logger.exception("event_name", ...)`). The outermost handler owns the error log;
  intermediate layers may attach context but must not emit duplicate error events.

### Formatting And Performance

- **Use lazy `%s` formatting with stdlib `logging`:** Never pass f-strings
  (`logger.debug(f"Loaded {payload}")`) to stdlib `logging` — f-strings evaluate eagerly
  even when the log level is disabled, wasting CPU and triggering serialization bugs.
  Write `logger.debug("Loaded %d records for %s", len(rows), tenant_id)`.
- **Guard expensive argument computation:** When computing an argument is costly, check
  `if logger.isEnabledFor(logging.DEBUG):` first; the argument expressions must be
  side-effect-free. Python's logging HOWTO allows caching that check in tight loops when
  configuration rarely changes; OpenTelemetry guidance is stricter — evaluate the enabled
  state per record and do not cache it.
- **With `structlog` native loggers, use keyword arguments directly:** `structlog` defers
  rendering until the processor pipeline runs, so `logger.debug("loaded", count=n)` is
  already lazy — the arguments are serialized only if the event is not filtered out.
- **Avoid proxy resolution in hot loops:** A module-scope `get_logger()` proxy resolves on
  each call, so bind a local logger once after configuration for tight loops:

```python
log = logger.bind()
for item in batch:
    log.debug("processing_item", item_id=item.id)
```

### Secrets And PII Redaction

- **Never log credentials, tokens, PII, or raw request headers.** Redact `Authorization`,
  cookies, API keys, passwords, and sensitive customer fields before binding or logging.
- **`SecretStr` only masks itself until `.get_secret_value()` is called.** Audit every
  code path that unwraps a `SecretStr` to ensure the plaintext value never reaches a log
  call.
- **Processor-level redaction is custom code.** structlog documents custom processors but
  no general first-party key-name redaction processor; add a processor that replaces
  sensitive key values with `[REDACTED]` before rendering as a defense-in-depth backstop.
  See `python-architecture-guide -> reference/observability-and-logging.md` for the
  canonical processor chain, key set, and exception caveats.

### Canonical Log Lines

- **Emit one structured `INFO` event per unit of work** — one HTTP request, queue message,
  scheduled job execution, or CLI invocation — carrying the outcome and elapsed duration.
  Log supplementary events (validation warnings, cache hits, retries) at `DEBUG` so
  production stays low-noise. The required per-unit-of-work field schema lives in
  `python-architecture-guide -> reference/observability-and-logging.md`.

### `pytest` And Structured Logs

- **`caplog` captures stdlib `logging`, not `structlog` native output.** If tests use
  `structlog.PrintLoggerFactory()` bypassing stdlib, `caplog` captures nothing. Test
  structured logs via `structlog.testing.capture_logs()` or keep `structlog` bridged
  through stdlib via `structlog.stdlib.ProcessorFormatter`.
