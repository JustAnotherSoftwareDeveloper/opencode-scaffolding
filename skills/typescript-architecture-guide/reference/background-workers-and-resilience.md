# Background Workers And Resilience

Offload slow, retryable, or externally coupled work from HTTP request handlers into
idempotent background workers, and bound every outbound network call with timeouts,
pooling, and backoff.

## BullMQ Production Patterns

When using Redis-backed BullMQ queues for background jobs:

- **Require `maxRetriesPerRequest: null` on worker `ioredis` connections:** Workers hold
  blocking Redis commands (`BZPOPMIN`) open indefinitely. Default finite retry limits cause
  `ioredis` to exhaust retries during transient network blips and silently stop consuming
  jobs:

```ts
import { Worker } from "bullmq";
import IORedis from "ioredis";

const connection = new IORedis(config.redisUrl, {
  maxRetriesPerRequest: null, // mandatory for BullMQ Worker blocking commands
});

const worker = new Worker(
  "billing-invoices",
  async (job) => {
    await billingService.finalizeInvoice(job.data);
  },
  {
    connection,
    concurrency: 10,
    limiter: { max: 100, duration: 1000 },
  },
);

worker.on("stalled", (jobId) => {
  logger.warn({ jobId }, "job stalled and scheduled for recovery");
});

worker.on("failed", (job, err) => {
  logger.error({ err, jobId: job?.id, attemptsMade: job?.attemptsMade }, "job failed");
});
```

- **Enforce at-least-once idempotency:** BullMQ delivers jobs at least once — network
  splits, crashes, or stalled-job recoveries re-execute handlers. Combine:
  1. **Enqueue deduplication** via deterministic `jobId` (`invoice-finalize-${invoiceId}`).
  2. **Database unique constraints / idempotency tables** (or atomic Redis `SET key 1 EX
     86400 NX`) inside the processor so duplicate execution never charges a card or sends
     an email twice.
- **Prevent stalled jobs:** BullMQ renews job locks periodically (`lockDuration`, default
  30s). Blocking the event loop with synchronous CPU work prevents lock renewal and
  triggers stalls (default `maxStalledCount: 1` fails the job permanently). Offload heavy
  CPU work to BullMQ **Sandboxed Processors** (separate process/worker file) or Web
  Workers / `worker_threads`.
- **Configure bounded retention and DLQ visibility:** Set explicit `removeOnComplete` and
  `removeOnFail` counts/ages (so Redis memory stays bounded while failed jobs remain
  inspectable for dead-letter triage and replay).
- **Graceful `SIGTERM` shutdown with a hard timeout:** `await worker.close()` stops
  claiming new jobs and waits for active jobs to settle — wrap it in a timeout shorter
  than Kubernetes `terminationGracePeriodSeconds`, then call `await connection.quit()`.

## Transactional Outbox Pattern

Never write to PostgreSQL and enqueue a BullMQ/Kafka job as two uncoordinated operations
(a crash between commit and enqueue silently drops the event; a rollback after enqueue
publishes phantom events). Instead:

1. Insert the domain change and an `outbox_events` row inside the **same** PostgreSQL
   `db.transaction(...)`.
2. Run a lightweight poller (`SELECT ... FOR UPDATE SKIP LOCKED`) or CDC relay to publish
   pending outbox rows with their `event_id` as the queue `jobId` and mark them published.

## Outbound HTTP Resilience, Pooling, And Backoff

- **Every outbound `fetch` must carry a deadline:** Pass `signal: AbortSignal.timeout(ms)`
  (or `AbortSignal.any([callerSignal, AbortSignal.timeout(ms)])`) so hung upstreams
  cannot exhaust worker concurrency.
- **Tune connection pools on Node.js (`undici` `Agent`):** Configure an explicit `Agent`
  (`connections`, `keepAliveTimeout`, `keepAliveMaxTimeout`) via `setGlobalDispatcher()`
  or per-client `dispatcher` so high-volume microservices do not exhaust sockets or hold
  stale keep-alives across rolling deploys.
- **Retry only transient failures with exponential backoff + full jitter:** Retry `429`,
  `502`, `503`, `504`, and connection resets — never blind-retry `400`/`401`/`403`/`404`/
  `422`, and never retry non-idempotent `POST` requests without an idempotency key. Honor
  `Retry-After` headers when present.
- **Bound every in-memory cache:** Never store unbounded entries in a module `Map`. Use
  an LRU cache with explicit `max` entry count and `ttl` so memory stays deterministic.
