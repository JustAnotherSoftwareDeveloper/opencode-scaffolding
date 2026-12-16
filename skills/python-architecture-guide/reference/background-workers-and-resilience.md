# Background Workers And Resilience

Architect background job processors and outbound network clients to survive transient
outages, network partitions, duplicate deliveries, poison-pill payloads, and rolling
container shutdowns without corrupting state.

## Choosing A Worker Stack

- **Dramatiq (Redis / RabbitMQ):** Clean, pragmatic actor model with built-in retry,
  backoff, age-limit, and graceful-shutdown middleware — low operational overhead for most
  enterprise Python services.
- **ARQ / Taskiq:** Native `asyncio` worker queues when job execution is predominantly
  non-blocking async I/O (`httpx`, `asyncpg`).
- **Celery:** Mature distributed workflows (chords, chains, canvas routing) for large
  multi-queue estates — requires deliberate tuning (`acks_late=True`,
  `reject_on_worker_lost=True`, `worker_prefetch_multiplier=1` for long jobs, explicit
  `task_soft_time_limit` / `task_time_limit`).

## Transactional Outbox Pattern

Publishing an event to RabbitMQ/Redis/Kafka directly after `session.commit()` creates a
dual-write failure window: if the broker call fails or the process crashes after commit,
the event is permanently lost.

Write both domain state and the outbound event to an `outbox_events` table **inside the
same database transaction**:

```python
async with uow:
    await uow.orders.add(order)
    await uow.outbox.add(
        OutboxEvent(
            event_id=uuid4(),
            event_type="order.created",
            payload={"order_id": str(order.id), "amount_cents": order.amount_cents},
            status=OutboxStatus.PENDING,
        )
    )
    await uow.commit()
```

A dedicated relay worker (using `SELECT ... FOR UPDATE SKIP LOCKED` in Postgres) or CDC
connector (Debezium) publishes pending rows and marks them dispatched, guaranteeing
at-least-once delivery.

## Idempotency And Dead Letter Queues (DLQ)

Because every durable queue guarantees **at-least-once** (not exactly-once) delivery,
every consumer must be idempotent:

- **Idempotency keys + DB unique constraints:** Carry a stable `idempotency_key` (UUID or
  deterministic business key) on every job and enforce uniqueness in the database (unique
  index + `ON CONFLICT DO NOTHING`) rather than relying on racy `if not exists` checks.
- **State-machine guards:** Check terminal state before executing side effects (e.g., skip
  charging if `invoice.status == InvoiceStatus.PAID`).
- **Dead Letter Queues (DLQ):** Route jobs that exhaust `max_retries` or raise
  non-retryable validation errors to a DLQ (or `failed_jobs` table) with full error
  context, alerting, and a safe replay tool — never let poison-pill payloads loop forever.

## Resilient Outbound Calls: Timeouts, Backoff + Jitter, And Circuit Breaking

- **Always set granular timeouts on shared HTTP clients:** Never leave `httpx` or
  `requests` without explicit timeouts, and never instantiate a client per call:

```python
import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

HTTP_TIMEOUT = httpx.Timeout(connect=5.0, read=15.0, write=5.0, pool=5.0)


@retry(
    retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError, TransientGatewayError)),
    wait=wait_exponential_jitter(initial=0.5, max=30.0, jitter=1.0),
    stop=stop_after_attempt(4),
    reraise=True,
)
async def post_charge(client: httpx.AsyncClient, payload: dict[str, object], idempotency_key: str) -> dict[str, object]:
    response = await client.post(
        "/v1/charges",
        json=payload,
        headers={"Idempotency-Key": idempotency_key},
    )
    if response.status_code in {429, 502, 503, 504}:
        raise TransientGatewayError(f"Transient HTTP {response.status_code}")
    response.raise_for_status()
    return response.json()
```

- **Only retry transient errors on idempotent operations:** Never retry `400`/`401`/`403`/
  `404`/`422` validation errors, and never retry non-idempotent POST calls without an
  idempotency key. Always add **jitter** (`wait_exponential_jitter`) to avoid thundering
  herds.
- **Bound in-memory state and caches:** Long-running workers leak memory via unbounded
  `@functools.lru_cache(maxsize=None)`, unpruned `dict` caches, or global lists retaining
  completed `asyncio.Task` references. Use `cachetools.TTLCache(maxsize=..., ttl=...)` or
  Redis, and diagnose leaks with `tracemalloc`.

## Graceful `SIGTERM` Shutdown

Container orchestrators send `SIGTERM` before `SIGKILL` (typically 30s grace period).
Workers must stop claiming new jobs immediately, finish in-flight jobs within the grace
window, flush telemetry/log queues, dispose DB pools, and exit `0`:

```python
import asyncio
import signal


async def run_worker(consumer: JobConsumer) -> None:
    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop_event.set)

    while not stop_event.is_set():
        job = await consumer.poll(timeout=1.0)
        if job is not None:
            await consumer.process(job)

    await consumer.drain_and_close()
```
