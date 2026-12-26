# Databases And Migrations

Default greenfield Enterprise JVM Kotlin persistence to **JetBrains Exposed 1.x +
Flyway**; maintain first-class parity for **Hibernate 7 / Spring Data JPA** (with
`kotlin-jpa`) and **jOOQ**.

## Greenfield Default: Exposed 1.x (`org.jetbrains.exposed.v1.*`)

Exposed `1.x` stabilized its API with **versioned `v1` package prefixes** — verify the
repository's Exposed major version before writing imports:

- **Core Gradle/Maven coordinates (group `org.jetbrains.exposed`):**
  - `org.jetbrains.exposed:exposed-core` (table/DSL abstractions)
  - `org.jetbrains.exposed:exposed-jdbc` (JDBC + HikariCP — default for Ktor/JVM services)
  - `org.jetbrains.exposed:exposed-r2dbc` (non-blocking R2DBC + Coroutines when reactive
    drivers are required)
  - `org.jetbrains.exposed:exposed-spring-boot4-starter` (Spring Boot 4 integration)
- **Critical `1.x` vs. `0.x` package distinction:**
  - **Exposed `1.x` (greenfield default):** Import from `org.jetbrains.exposed.v1.core.*`,
    `org.jetbrains.exposed.v1.jdbc.*`, or `org.jetbrains.exposed.v1.r2dbc.*`.
  - **Exposed `0.x` (brownfield only):** Legacy `org.jetbrains.exposed.sql.*` — preserve
    only in unmigrated `0.x` repositories.
- **Prefer Exposed DSL over DAO entities:** The type-safe SQL DSL (`Table` + explicit
  `selectAll().where { ... }` + mapping `ResultRow` to immutable domain `data class`es)
  eliminates hidden lazy loading, N+1 queries, and detached-entity surprises:

```kotlin
import org.jetbrains.exposed.v1.core.Table
import org.jetbrains.exposed.v1.core.eq
import org.jetbrains.exposed.v1.jdbc.Database
import org.jetbrains.exposed.v1.jdbc.selectAll
import org.jetbrains.exposed.v1.jdbc.transactions.transaction

internal object OrdersTable : Table("orders") {
    val id = uuid("id")
    val status = varchar("status", 32)
}

suspend fun findOrder(db: Database, ioDispatcher: CoroutineDispatcher, id: UUID): Order? =
    withContext(ioDispatcher) {
        transaction(db) {
            OrdersTable.selectAll().where { OrdersTable.id eq id }.singleOrNull()?.let { row ->
                Order(id = OrderId(row[OrdersTable.id]), status = OrderStatus.valueOf(row[OrdersTable.status]))
            }
        }
    }
```

- **Transaction and coroutine discipline:** Wrap blocking `exposed-jdbc` `transaction(db)
  { ... }` blocks on a bounded I/O dispatcher (`withContext(ioDispatcher) { transaction(db)
  { ... } }` or `org.jetbrains.exposed.v1.jdbc.transactions.suspendTransaction` /
  `v1.r2dbc.transactions.suspendTransaction`; avoid `0.x`-era `newSuspendedTransaction`,
  which is deprecated in `1.x`) sized to HikariCP's pool limit — never run blocking JDBC
  calls directly on Ktor/Netty event-loop threads. Never hold a database transaction open
  across outbound HTTP calls.

## First-Class Parity: Hibernate 7 / Spring Data JPA And jOOQ

- **Hibernate 7 in Kotlin:** Apply `kotlin-jpa`, ban `data class` on `@Entity` (see
  `kotlin-style-guide -> reference/jvm-interop-and-framework-style.md`), set
  `spring.jpa.open-in-view=false`, mark `*ToOne` associations `FetchType.LAZY`, use
  `GenerationType.SEQUENCE` with `allocationSize` (not `IDENTITY`) for Postgres batching,
  and project read-only queries directly into DTO classes or `@EntityGraph` fetches to
  eliminate N+1 queries.
- **jOOQ parity:** Excellent for complex analytical SQL or schema-first teams using
  jOOQ codegen against a Testcontainers-migrated Flyway schema.

## Schema Migrations With Flyway

- **Never use `SchemaUtils.create(...)` or `hibernate.ddl-auto=update` in production.**
  Manage every schema change through versioned, immutable Flyway SQL migrations
  (`db/migration/V001__create_orders.sql`).
- **Expand-and-contract zero-downtime migrations:** Split destructive changes (column
  renames, drops, `NOT NULL` additions on populated tables) across separate backward-
  compatible releases: (1) add nullable column / dual-write, (2) backfill + verify,
  (3) switch reads, (4) drop old column in a later release. Treat unapproved destructive
  schema contraction as a blocker.
- **Pool sizing:** Size HikariCP pools conservatively (`maximumPoolSize` matched to DB
  CPU/connection budgets, not thread counts) and set explicit `connectionTimeout` and
  `leakDetectionThreshold`.
