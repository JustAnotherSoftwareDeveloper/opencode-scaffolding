# Background Workers And Resilience

Design asynchronous Go workers around transactional durability, idempotent message
processing, bounded concurrency, jittered retries, and deterministic graceful drain.

For code-level goroutine ownership, channel sizing, and `errgroup` idioms, load
`go-style-guide` and consult
`go-style-guide -> reference/concurrency-and-goroutine-lifecycles.md`.

## Transactional Outbox Pattern

Never dual-write to PostgreSQL and a message broker (Kafka, NATS JetStream, RabbitMQ,
SQS) inside the same request handler—if the broker publish fails after commit, state
silently diverges.

- **Atomic write:** Insert domain state and an outbox row (`id`, `topic`, `key`,
  `payload`, `created_at`, `published_at`) inside the same `pgx.Tx`.
- **Concurrent relay with `FOR UPDATE SKIP LOCKED`:** Claim small batches (for example,
  50–100 rows) in a dedicated relay worker transaction using
  `SELECT ... FROM outbox WHERE published_at IS NULL ORDER BY id LIMIT $1 FOR UPDATE SKIP LOCKED`,
  publish to the broker with bounded timeouts, and mark rows published before
  committing. Multiple relay replicas run safely in parallel without double-claiming
  rows.
- **Retention cleanup:** Prune published outbox rows via periodic partitioned drops or
  batched deletes so table bloat does not degrade relay latency.

## Idempotent Consumers And Dead-Letter Routing

At-least-once delivery means every consumer receives duplicate messages during broker
rebalances, network blips, or worker crashes.

- **Natural or explicit deduplication:** Persist `event_id` (or domain idempotency key)
  in a unique-indexed `processed_events` table inside the same transaction as the
  consumer's state mutation (`INSERT ... ON CONFLICT DO NOTHING`). Treat a conflict as
  an already-applied event and acknowledge it cleanly.
- **Acknowledge after durable commit:** Commit Kafka offsets or ack NATS/RabbitMQ/SQS
  messages only after the database transaction succeeds.
- **Dead-letter topics (DLT):** Distinguish transient failures (timeouts, `503`,
  PostgreSQL `40001` serialization errors) from permanent poison payloads (malformed
  schema, unknown enum). Route permanent errors and messages exceeding `max_attempts`
  to a DLT with original headers, error reason, and failure timestamp rather than
  blocking the partition indefinitely.

## Bounded Concurrency And Backpressure

Unbounded `go handleMessage(msg)` spawns inside a consumer loop cause OOM crashes and
saturate database pools during queue backlogs.

- **Cap in-flight work explicitly:** Bound worker concurrency with
  `errgroup.SetLimit(maxWorkers)` or a buffered semaphore channel sized below the
  worker's database pool `MaxConns` (leaving headroom for health checks and background
  heartbeats).
- **Preserve per-key ordering when required:** When events for the same aggregate ID
  must execute sequentially, shard work deterministically across fixed worker queues
  (`hash(aggregateID) % numShards`) or rely on broker partition ordering with
  per-partition sequential commits.

## Retries, Backoff With Jitter, And Circuit Breaking

- **Retry only transient errors:** Check explicit error classification (network
  timeouts, `429 Too Many Requests`, `503 Service Unavailable`, PostgreSQL `40001`).
  Fail fast on `400`/`401`/`403`/`404` and domain validation errors.
- **Exponential backoff with full jitter:** Cap the shift exponent before scaling (for
  example, `delay := baseDelay << min(attempt, 10)` clamped with `min(maxDelay, delay)`
  or iterative doubling capped at `maxDelay`, then `rand.N(delay)` from `math/rand/v2`)
  so large attempt counts never overflow signed `time.Duration` (`int64`) and panic
  `rand.N`. Always `select` on both the timer and `<-ctx.Done()` so shutdown cancels
  pending retries immediately.
- **Circuit breaking:** Wrap unstable downstream HTTP/RPC dependencies in a bounded
  circuit breaker (tracking consecutive failures or error ratio over a rolling window)
  so prolonged outages fail fast and protect upstream worker pools from cascading
  timeouts.

## Distributed Scheduling And Graceful Drain

- **Prevent duplicate cron executions:** When running N replicas of a scheduled job,
  acquire a PostgreSQL session advisory lock (`pg_try_advisory_lock`) on a dedicated
  pinned `*pgxpool.Conn` (avoid behind PgBouncer transaction pooling, which detaches
  session locks across transactions) or use a database lease row with TTL before
  running the tick, releasing or expiring cleanly if the leader crashes.
- **Graceful `SIGTERM` drain:** On context cancellation, stop polling the broker or
  outbox immediately, let active handlers finish within a bounded drain window (shorter
  than Kubernetes `terminationGracePeriodSeconds`), commit completed offsets, and close
  broker clients before closing the database pool.
