# Background Workers And Resilience

Design asynchronous Kotlin workers for at-least-once delivery, bounded concurrency, and
clean container shutdown so transient failures never lose or duplicate business state.

## Transactional Outbox And Messaging

- **Never dual-write DB + broker directly:** Committing a Postgres row and then calling
  `kafkaProducer.send(...)` leaves orphaned state when the process crashes in between.
  Persist an outbox event row inside the same Exposed or JPA database transaction, then
  relay it via a polling publisher (with `FOR UPDATE SKIP LOCKED`) or Debezium CDC.
- **Idempotent consumers:** Every Kafka, RabbitMQ, or SQS consumer must tolerate
  duplicate delivery using a deduplication table (`message_id` unique key) or naturally
  idempotent state transitions.
- **Dead-letter topics (DLT):** Route poison-pill deserialization or permanently rejected
  messages to a DLT with original headers and failure metadata after bounded retries —
  never spin indefinitely on a malformed payload.

## Distributed Scheduling

- When running multiple service replicas, protect scheduled jobs with **ShedLock** (or
  Postgres advisory locks / `SELECT ... FOR UPDATE SKIP LOCKED`) so only one instance
  executes a periodic sweep at a time.
- Keep scheduled jobs short, idempotent, and resumable across pod restarts.

## Coroutine Backpressure, Retries, And Timeouts

- **Bound in-flight concurrency explicitly:** Use a `kotlinx.coroutines.sync.Semaphore`
  or bounded `Channel(capacity = N)` (or `flow.flatMapMerge(concurrency = N)`) when
  fanning out work — unbounded `items.map { async { ... } }.awaitAll()` exhausts DB
  pools, file descriptors, and downstream rate limits.
- **Bounded retries with jitter:** Retry only transient failures (`IOException`, HTTP
  429/503, serialization-conflict SQL states) with exponential backoff + jitter and an
  overall `withTimeout(...)` budget. Always rethrow `CancellationException` before any
  retry catch block.
- **Circuit breakers and bulkheads:** Wrap unstable downstream integrations with
  Resilience4j (`resilience4j-kotlin` coroutine extensions) or Spring Framework 7
  resilience annotations where appropriate.

## Graceful `SIGTERM` Drain

- Cancel the worker supervisor scope on `SIGTERM` / `ApplicationStopping`, stop pulling
  new broker partitions or poll batches immediately, await in-flight message completion
  up to the orchestrator's `terminationGracePeriodSeconds`, commit offsets for completed
  work, and close connection pools deterministically.
