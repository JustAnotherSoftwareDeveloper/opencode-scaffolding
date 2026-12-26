# Databases And Migrations

Default greenfield and enterprise relational persistence to **Hibernate 7 / Jakarta
Persistence 3.2 + Spring Data JPA**, **HikariCP**, and **Flyway** on PostgreSQL, with
**jOOQ** and **Spring Data JDBC** as first-class complementary tools where their strengths
fit best.

## HikariCP Pooling Under Virtual Threads

Virtual threads remove Tomcat's 200-thread cap, allowing thousands of concurrent requests
to reach the database pool at once:

- **Keep connection pools tight:** Oversized pools degrade database throughput via lock
  contention and context switching. Start near `10–30` connections per service instance
  (validated under load against total DB `max_connections` across replicas) rather than
  scaling pool size to match virtual thread counts.
- **Fail fast on saturation:** Set an explicit `spring.datasource.hikari.connection-timeout`
  (e.g., `3000–5000 ms`, never infinite/excessive waits) so saturated instances shed load
  instead of piling parked virtual threads in heap.
- **Leak detection & PgBouncer:** Enable `leak-detection-threshold` in staging/dev to
  catch unclosed connections; when running behind PgBouncer in transaction pooling mode,
  disable server-side prepared statements (`prepareThreshold=0` on PostgreSQL JDBC).

## Hibernate 7 / Jakarta Persistence 3.2 Guardrails

Hibernate is effective when disciplined and a frequent source of N+1 queries and pool
exhaustion when left on defaults. Enforce these non-negotiable rules:

- **Disable Open Session In View (OSIV):** Always set `spring.jpa.open-in-view=false`.
  OSIV holds DB connections open during JSON serialization and hides N+1 queries until
  production pool exhaustion.
- **Explicit `FetchType.LAZY` on all associations:** JPA defaults `@ManyToOne` and
  `@OneToOne` to `EAGER`. Always annotate `@ManyToOne(fetch = FetchType.LAZY)` and
  `@OneToOne(fetch = FetchType.LAZY)` — fetch associations explicitly per query using
  `JOIN FETCH`, `@EntityGraph`, or read-only DTO `record` constructor projections
  (`select new com.acme.OrderSummary(o.id, c.name) from Order o join o.customer c`).
- **Never paginate with collection `JOIN FETCH` (`HHH90003004`):** Combining `Pageable`
  with a `JOIN FETCH` on a `@OneToMany` forces Hibernate to load the entire result set into
  JVM memory and slice it there. Use two-step ID pagination (query page of IDs first, then
  fetch entities by `id IN (:ids)` with `JOIN FETCH`) or DTO projections.
- **Proxy-safe `equals` and `hashCode`:** Never use `getClass() == o.getClass()`, mutable
  fields, or Lombok `@Data` on `@Entity` classes. Prefer an immutable unique natural/
  business key (`instanceof` + getters), or when no natural key exists, Hibernate's
  proxy-safe pattern using `HibernateProxy` effective class and a constant class-level
  `hashCode()` (matching non-null IDs in `equals` so transient entities stay valid in
  `Set`s across persist).
- **Use `SEQUENCE` over `IDENTITY` for JDBC batching:** `GenerationType.IDENTITY` forces
  Hibernate to execute every `INSERT` immediately to read the generated key, **completely
  disabling JDBC insert batching**. Default to `GenerationType.SEQUENCE` with
  `@SequenceGenerator(..., allocationSize = 50)` (matched by `INCREMENT BY 50` in SQL)
  plus `hibernate.jdbc.batch_size=50`, `hibernate.order_inserts=true`, and
  `hibernate.order_updates=true`.
- **Hibernate 7 `StatelessSession` batching regression:** Global `hibernate.jdbc.batch_size`
  is **no longer automatically applied** to `StatelessSession` in Hibernate 7. For bulk
  writes without persistence-context overhead, explicitly call
  `session.setJdbcBatchSize(50)` or use `session.insertMultiple(...)` /
  `deleteMultiple(...)`.
- **Locking and cascading:** Add `@Version` for optimistic locking on concurrently
  mutated aggregates; use `@Lock(LockModeType.PESSIMISTIC_WRITE)` only on short, bounded
  critical rows. Never put `CascadeType.REMOVE` or `CascadeType.ALL` on `@ManyToMany`
  (cascades delete shared entities across unrelated parents).

## `@Transactional` Boundary Traps

- **Self-invocation bypasses Spring proxies:** Calling `this.saveInTx()` from another
  method in the same bean skips `@Transactional` completely; extract the transactional
  method into a collaborating bean or use `TransactionTemplate`.
- **Checked exceptions do not trigger rollback by default:** Spring rolls back on
  `RuntimeException` and `Error` only; declare `rollbackFor = Exception.class` if checked
  exceptions can leave partial DB state.
- **Keep external I/O outside transactions:** Never call outbound HTTP APIs, send emails,
  or wait on slow queues inside an `@Transactional` method — it holds a HikariCP
  connection open for the entire remote latency. Use the Transactional Outbox pattern.
- **Read-only transactions:** Annotate query-only service methods with
  `@Transactional(readOnly = true)` to skip Hibernate dirty checking and enable read-
  replica routing.

## Complementary SQL Tools (`jOOQ` And Spring Data JDBC)

- **jOOQ alongside Hibernate:** Pair Hibernate (transactional write aggregates) with
  **jOOQ** for complex reporting, analytics, CTEs, window functions, PostgreSQL-specific
  SQL, and high-throughput read models where JPQL/Criteria becomes unreadable.
- **Spring Data JDBC:** Strong alternative for greenfield services whose domain models are
  flat DDD aggregates without object-graph caching or lazy loading.

## Zero-Downtime Migrations (Flyway & Liquibase)

- **Never use `spring.jpa.hibernate.ddl-auto=update` in production:** Set
  `ddl-auto=validate` (or `none`) and own every schema change via versioned **Flyway**
  SQL migrations (`V1__create_orders.sql`) committed to Git (or **Liquibase** XML/YAML/SQL
  changelogs in brownfield estates).
- **Expand-Contract for zero downtime:** Deploy additive schema changes (nullable columns,
  new tables, dual-write) first; backfill in batches; switch reads; drop old columns only
  in a later release after no running pod references them.
- **PostgreSQL locking safety:** Set `SET lock_timeout = '3s';` before `ALTER TABLE` so a
  blocked DDL fails safely instead of queuing every application query behind an
  `ACCESS EXCLUSIVE` lock. Run `CREATE INDEX CONCURRENTLY` in its own non-transactional
  Flyway migration (or Liquibase `runInTransaction="false"`).
- **Pre-deploy execution:** Run migrations as an isolated pre-deploy init job/container
  (or guarded single-runner step) rather than letting 10 application pods race on startup.
