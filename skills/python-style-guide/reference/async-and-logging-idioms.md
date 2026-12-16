# Async And Logging Idioms

Code-level patterns for writing safe `async`/`await` code, clean structured logs, and
concise docstrings without leaking secrets or burying failures.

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

- **Never use `print()` for application diagnostics:** Always obtain a module-scoped logger
  (`logger = structlog.get_logger(__name__)` or `logger = logging.getLogger(__name__)`).
- **Emit structured key-value events, not formatted prose sentences:** With `structlog`,
  pass a stable snake_case event name plus structured fields so log aggregators index fields
  without regexes:

```python
logger.info(
    "invoice_charged",
    invoice_id=str(invoice.id),
    amount_cents=invoice.amount_cents,
    currency=invoice.currency,
)
```

- **Use lazy `%s` formatting with stdlib `logging` (Google Python Style Guide):** Never pass
  f-strings (`logger.debug(f"Loaded {payload}")`) to stdlib `logging` — f-strings evaluate
  eagerly even when the log level is disabled, wasting CPU and triggering serialization
  bugs. Write `logger.debug("Loaded %d records for %s", len(rows), tenant_id)`.
- **Log exceptions once at the handling boundary, never at every frame:** Do not log an
  error and immediately re-raise in every layer ("log-and-throw spam"). Let domain
  exceptions bubble to the service/CLI/HTTP boundary and log once with `exc_info=True`
  (or `logger.exception("order_failed", order_id=...)`).
- **Never log credentials, tokens, PII, or raw request headers:** Redact `Authorization`,
  cookies, API keys, passwords, and sensitive customer fields before binding or logging.
  Remember `SecretStr` only masks itself until `.get_secret_value()` is called.
- **Libraries never configure root logging:** Reusable library packages only emit logs to
  their package logger and attach `logging.NullHandler()` at the package root — handler,
  formatter, and level configuration belong exclusively to the application composition root.

## Comments And Docstrings

- **Follow Google-style docstrings without duplicating PEP 484 types:** Public modules,
  classes, functions, and methods get a crisp one-line imperative summary ending in a
  period (satisfying Ruff `D400`), followed by `Args:`, `Returns:`, and `Raises:` only
  when they add contract information beyond the signature (units, invariants, side effects,
  failure conditions). Never repeat type annotations inside `Args:` or `Returns:`:

```python
def calculate_backoff(attempt: int, *, base_seconds: float = 0.5, cap_seconds: float = 30.0) -> float:
    """Compute bounded exponential backoff delay in seconds.

    Args:
        attempt: Zero-based retry attempt index (must be >= 0).
        base_seconds: Initial delay before jitter.
        cap_seconds: Upper bound applied after exponential growth.

    Raises:
        ValueError: If attempt is negative or timing bounds are non-positive.
    """
```

- **Write comments for *why*, never *what*:** Explain non-obvious invariants, protocol
  quirks, concurrency ordering, or workarounds (with issue/RFC references). Delete narrated
  step-by-step comments and commented-out code (Ruff `ERA001`).
- **Remember `-OO` strips `__doc__`:** Never build runtime validation, CLI parsing, or
  business logic that crashes when `fn.__doc__` is `None`.
- **Match existing repo docstring style in brownfield code:** If an existing project uses
  NumPy or Sphinx/reST docstrings, match it rather than creating churn.
