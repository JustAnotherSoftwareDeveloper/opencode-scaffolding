# Enterprise Databases, Wire, And CLI

Verify SQL queries, Flyway migrations, HTTP integrations, and CLI contracts against real
engines and wire seams rather than brittle in-memory SQL emulators.

## Real Postgres With Testcontainers 2.0 And Exposed 1.x / Flyway

- **Never substitute H2 for Postgres in integration tests:** H2 diverges on `JSONB`,
  `FOR UPDATE SKIP LOCKED`, partial indexes, sequences, and Flyway Postgres syntax.
- **Singleton Testcontainers lifecycle:** Use Testcontainers 2.0 coordinates
  (`org.testcontainers:testcontainers-postgresql` and
  `org.testcontainers.postgresql.PostgreSQLContainer`, renamed from 1.x `postgresql`),
  start one shared `PostgreSQLContainer` (explicit pinned image tag such as
  `postgres:17-alpine`, never `:latest`) per test JVM using a companion singleton or
  Spring Boot `@ServiceConnection`, run Flyway migrations once at startup, and isolate
  each test by truncating tables (or distinct tenant/order IDs) between tests.
- **Exposed 1.x integration tests:** Import `org.jetbrains.exposed.v1.core.*` and
  `org.jetbrains.exposed.v1.jdbc.*`, test real constraints (unique keys, foreign keys,
  optimistic version collisions, transaction rollbacks), and verify Flyway migrations
  apply cleanly from scratch.
- **Hibernate N+1 and `@Transactional` test traps:** When testing JPA repositories, avoid
  annotating an integration test `@Transactional` if you want to verify real commit/flush
  constraints and lazy-loading boundaries; wrap `DataSource` with `datasource-proxy` to
  assert exact SQL query counts and catch N+1 regressions deterministically.
- **Docker daemon availability:** If the environment has no Docker daemon, report
  Testcontainers-backed checks honestly as blocked/skipped (`PARTIAL`) rather than
  silently downgrading to H2.

## WireMock 3 And Contract Testing

- Use **`WireMockExtension`** (`@RegisterExtension`, `.dynamicPort()`) for testing real
  HTTP client retries, timeouts, 429/503 fault injection, and header/JSON wire formats.
  Reset stubs between tests so ordering cannot leak.
- Add **Pact JVM** or OpenAPI schema validation when services own external consumer
  contracts across teams.

## Clikt 5.x CLI Testing

- Test Clikt 5 commands in-process via `com.github.ajalt.clikt.testing.test`:

```kotlin
import com.github.ajalt.clikt.testing.test

@Test
fun writesJsonResultToStdoutAndExitsZero() {
    val result = MigrateCommand(FakeMigrationRunner()).test("--env staging")
    assertThat(result.statusCode).isEqualTo(0)
    assertThat(result.stdout).contains("\"applied\":2")
    assertThat(result.stderr).isEmpty()
}
```

- Assert `statusCode`, `stdout`, and `stderr` separately for both happy paths and invalid
  flag/error exit paths. Add one subprocess smoke test on the built distribution or
  native binary in CI when packaging changes.
