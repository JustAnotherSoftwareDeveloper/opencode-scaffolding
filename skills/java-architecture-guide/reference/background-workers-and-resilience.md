# Background Workers And Resilience

Decouple slow, retryable, and cross-service work from request threads using durable
outboxes, idempotent consumers, distributed lock guards, and bounded resilience controls.

## Transactional Outbox Pattern

Never commit a database transaction and then publish a Kafka/RabbitMQ event in two
separate uncoordinated calls (a crash between them silently drops events or publishes
uncommitted state):

- Persist the domain change and an outbox event row **in the same ACID DB transaction**.
- Relay outbox rows asynchronously via **Spring Modulith's Event Publication Registry**
  (`@ApplicationModuleListener` backed by JPA/JDBC tables with automatic retry/completion
  tracking), **Debezium** CDC (PostgreSQL logical replication), or a polling publisher using
  `SELECT ... FOR UPDATE SKIP LOCKED` in small batches.

## Messaging Consumers (Kafka, RabbitMQ, JMS)

- **Idempotency is mandatory:** Brokers guarantee at-least-once delivery. Deduplicate
  using a deterministic `eventId` / idempotency key enforced by a database `UNIQUE`
  constraint (or atomic upsert) rather than fragile in-memory check-then-act sets.
- **Dead Letter Topics / Queues (DLT/DLQ):** Configure bounded retries with exponential
  backoff + jitter for transient failures (`SocketTimeoutException`, `503`), and route
  non-retryable poison messages (deserialization errors, schema violations) immediately to
  a DLT with original headers and exception metadata preserved.
- **Manual offset/ack discipline:** Acknowledge messages only after durable side effects
  commit; keep consumer concurrency bounded and aligned with Kafka partition counts.

## Distributed Scheduling (`ShedLock`, `JobRunr`, `Quartz`)

A bare Spring `@Scheduled` method runs **on every deployed replica simultaneously**,
causing duplicate billing runs, race conditions, and duplicate emails:

- For lightweight periodic cron tasks across multiple pods, guard `@Scheduled` methods
  with **ShedLock** (`@SchedulerLock(name = "...", lockAtLeastFor = "...", lockAtMostFor = "...")`
  backed by PostgreSQL or Redis).
- For durable, observable background job queues with retries, dashboards, and delayed
  scheduling, use **JobRunr** or clustered **Quartz** rather than building ad-hoc DB
  polling loops.

## Resilience, Backpressure, And Caching

- **Spring Framework 7 native resilience vs. Resilience4j:** Spring Boot 4 / Framework 7
  provides native `@Retryable` and `@ConcurrencyLimit` annotations for common retry and
  concurrency-cap needs without extra libraries; reach for **Resilience4j** when you need
  sliding-window circuit breakers, rate limiters, or distributed bulkhead metrics.
- **Bounded `Semaphore` backpressure under virtual threads:** Virtual threads make it
  trivial to overwhelm downstream services. Guard fan-out calls with a `Semaphore` and
  always use timed acquisition (`semaphore.tryAcquire(2, TimeUnit.SECONDS)`) so excess
  requests fail fast with `503` instead of piling up unboundedly on the heap.
- **Explicit timeouts on every outbound client:** Configure both **connect timeout** and
  **read/response timeout** on `RestClient` / JDK `HttpClient` / Kafka producers; never
  ship infinite default socket timeouts. Apply retries only to idempotent operations (or
  operations carrying an idempotency key) with exponential backoff and full jitter.
- **Bounded caches (`Caffeine`):** Never use an unbounded `ConcurrentHashMap` as an
  in-memory cache. Use **Caffeine** with explicit `maximumSize(...)` and
  `expireAfterWrite(...)` / `expireAfterAccess(...)`, and export cache hit/eviction stats
  to Micrometer.

## Graceful Drain On `SIGTERM`

Ensure Kafka listeners, RabbitMQ consumers, virtual-thread executors, and scheduled pools
stop accepting new work on `SIGTERM`, wait up to a bounded shutdown timeout for active
handlers to finish, and release HikariCP connections last so in-flight work completes
without partial writes.
