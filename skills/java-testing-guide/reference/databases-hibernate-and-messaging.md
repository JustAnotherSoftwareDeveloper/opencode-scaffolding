# Databases, Hibernate, And Messaging

Test persistence, migrations, Hibernate mappings, and message brokers against **real
containers** via **Testcontainers Java 2.0**, and assert SQL query counts deterministically
so N+1 regressions fail CI before production.

## Testcontainers Java 2.0 And Singleton Reuse

Testcontainers Java 2.0 renamed modules to `testcontainers-*` (`org.testcontainers:testcontainers-postgresql`,
`testcontainers-kafka`, `testcontainers-rabbitmq`, `testcontainers-junit-jupiter`),
relocated container classes (`org.testcontainers.postgresql.PostgreSQLContainer`,
replacing 1.x `org.testcontainers.containers.PostgreSQLContainer<?>` and removing
self-referential `<?>` generics), dropped JUnit 4 support, and requires explicit Docker
image tags (e.g., `"postgres:17-alpine"`):

- **Use singleton container reuse:** Declare `@Bean @ServiceConnection` containers in a
  shared `@TestConfiguration` (reused across every test sharing the cached Spring
  TestContext) or `static final` containers started once per JVM when multiple contexts
  exist (never instance `@Container` fields restarting Postgres per test class). Spring
  Boot's **`@ServiceConnection`** wires JDBC URLs, credentials, and Kafka bootstrap
  servers automatically without `@DynamicPropertySource` boilerplate:
  ```java
  import org.testcontainers.postgresql.PostgreSQLContainer;

  @TestConfiguration(proxyBeanMethods = false)
  public class TestcontainersConfig {
      @Bean
      @ServiceConnection
      PostgreSQLContainer postgres() {
          return new PostgreSQLContainer("postgres:17-alpine");
      }
  }
  ```
- **Never substitute H2 for PostgreSQL/MySQL:** H2 hides native SQL dialect syntax,
  `CREATE INDEX CONCURRENTLY`, `JSONB`, row-locking semantics, sequence allocation, and
  Flyway migration errors.
- **CI & cleanup hygiene:** Leave Ryuk enabled in CI so crashed runs do not leak orphaned
  containers; allow opt-in `.withReuse(true)` only for local developer runs.

## The `@Transactional` Test Trap (And How To Clean DB State)

Putting `@Transactional` on a `@SpringBootTest` test class to auto-rollback data creates
three dangerous false positives:

1. **Hides `LazyInitializationException`:** The test transaction keeps the Hibernate
   persistence context open across the entire test, masking lazy-load bugs that crash in
   production once the service transaction closes.
2. **Hides constraint & flush errors:** Hibernate defers SQL `INSERT`/`UPDATE` until
   flush; a rolled-back test may never flush unless you explicitly call
   `entityManager.flush(); entityManager.clear();` (which you MUST do inside `@DataJpaTest`
   tests before asserting reads so Hibernate actually queries Postgres instead of
   returning the L1 cache object!).
3. **Breaks `RANDOM_PORT` HTTP, `REQUIRES_NEW`, and async threads:** A real HTTP request
   handled on Tomcat's thread runs in a separate DB connection and **cannot see**
   uncommitted rows inserted inside the test method's `@Transactional` block.

**Solution:** Use `@Transactional` + `flush()`/`clear()` only in narrow `@DataJpaTest`
repository tests. For `@SpringBootTest(webEnvironment = RANDOM_PORT)` and multi-threaded
`*IT` tests, do **not** annotate the test `@Transactional` — reset tables cleanly between
tests with a small `@BeforeEach` `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` helper (or
unique per-test aggregate IDs).

## Runtime SQL Query-Count & N+1 Regression Assertions

ArchUnit cannot detect runtime N+1 queries; catch them deterministically in `*IT` tests
using **`datasource-proxy-spring-boot-starter`** (`decorator.datasource.datasource-proxy.count-query=true`):

```java
QueryCountHolder.clear();
var orders = orderService.listRecentWithItems();
assertThat(orders).hasSize(5);
assertThat(QueryCountHolder.getGrandTotal().getSelect()).isEqualTo(1);
```

Run query-count assertions on every critical list/detail endpoint and Hibernate
repository method so an accidental `EAGER` fetch or missing `JOIN FETCH` fails CI
immediately.

## Flyway Migration And Messaging Broker Integration Tests

- **Flyway verification:** Let real Flyway migrations execute against the fresh
  Testcontainers PostgreSQL instance with `spring.jpa.hibernate.ddl-auto=validate` — this
  proves both that every `V*__*.sql` migration applies cleanly from scratch and that
  Hibernate entity mappings match the migrated schema.
- **Kafka / RabbitMQ / Outbox tests:** Use `testcontainers-kafka` (or Redpanda) /
  `testcontainers-rabbitmq` + **Awaitility** (`await().atMost(Duration.ofSeconds(10))`)
  to verify consumer deserialization, duplicate-event idempotency (sending the same
  `eventId` twice produces one state change), retry backoff, and Dead Letter Topic routing.
  Prefer real broker Testcontainers over `EmbeddedKafka` whenever Docker is available.
