# Test Architecture And Layers

Separate fast in-memory unit tests from Docker/network integration tests at the build-
plugin level so local iteration finishes in seconds while full CI verification proves real
infrastructure behavior.

## Unit (`*Test`) vs. Integration (`*IT`) Split

- **Maven Surefire vs. Failsafe:**
  - **`maven-surefire-plugin`** runs `*Test.java` during the `test` phase (fast unit
    tests, slice tests without Docker, ArchUnit rules — target seconds, zero external I/O).
  - **`maven-failsafe-plugin`** runs `*IT.java` during `integration-test` and checks
    failures during `verify` (Testcontainers PostgreSQL/Kafka, WireMock, full
    `@SpringBootTest` HTTP flows). Always bind both `<goal>integration-test</goal>` and
    `<goal>verify</goal>`, and **always invoke `./mvnw verify`** — running
    `./mvnw integration-test` skips the `verify` check and exits 0 even when `*IT` fails!
- **Gradle 9 parity:** Use the built-in **`jvm-test-suite`** plugin to declare a separate
  `integrationTest` source set (`src/integrationTest/java`) and task wired into `check`,
  keeping `test` fast and isolated from integration dependencies.
- **Selective filtering with `@Tag`:** Tag slow, flaky-quarantine, or contract subsets
  (`@Tag("contract")`, `@Tag("slow")`) and filter via Surefire/Failsafe `<groups>` /
  `-Dgroups=...` without inventing separate Maven profiles for every subset.

## JUnit 6, JUnit 5, And JUnit Vintage Migration

- **JUnit 6 (greenfield default on Java 17+/25 LTS):** Synchronizes Platform, Jupiter,
  and Vintage under a unified `6.x` version scheme (import `org.junit:junit-bom`), adopts
  JSpecify nullability natively, adds `CancellationToken`, ships a built-in JFR test
  listener, and guarantees deterministic `@Nested` execution order. Existing JUnit 5
  `@Test`, `@BeforeEach`, and extensions migrate cleanly.
- **JUnit Vintage (legacy JUnit 4 estates only):** Include `junit-vintage-engine`
  strictly as a temporary bridge while running OpenRewrite `JUnit4to5Migration` to
  replace `@Rule`/`@ClassRule`/`@RunWith` with JUnit Jupiter extensions; ban `junit:junit`
  via `maven-enforcer-plugin` once migration completes.

## JUnit Extension Model And Dynamic Tests

- Replace legacy inheritance-based `AbstractBaseTest` hierarchies with composable JUnit
  Jupiter **Extensions** implementing `BeforeEachCallback`, `AfterEachCallback`,
  `ParameterResolver`, or `TestExecutionExceptionHandler`.
- Prefer **`@RegisterExtension`** (programmatic field registration, e.g.,
  `WireMockExtension`) when an extension needs runtime configuration, and **`@ExtendWith`**
  for declarative extensions (`MockitoExtension`, `SpringExtension`).
- Use **`@TestFactory`** returning `Stream<DynamicTest>` when test cases must be
  generated dynamically from specification files (such as golden JSON/protocol fixture
  directories).

## Verified Fakes vs. Mockito 5 & JDK 21+ `JEP 451` `-javaagent`

- **Fakes first:** Build simple in-memory fakes for domain repository/gateway ports
  instead of mocking 5 collaborators per test.
- **JDK 21+ `JEP 451` Mockito agent trap:** Mockito's inline mock maker attaches
  `byte-buddy-agent` dynamically, which prints warnings on JDK 21+ and faces future JVM
  disallowance. Bind `maven-dependency-plugin`'s `properties` goal (in `initialize`) so
  Maven exposes `${org.mockito:mockito-core:jar}`, then attach Mockito statically while
  preserving JaCoCo's `@{argLine}`:
  ```xml
  <configuration>
    <argLine>@{surefireArgLine} -javaagent:${org.mockito:mockito-core:jar}</argLine>
  </configuration>
  ```
  Initialize `<surefireArgLine></surefireArgLine>` in `<properties>` so Surefire does not
  pass a literal `@{surefireArgLine}` token when JaCoCo is skipped (and use
  `-XX:+EnableDynamicAgentLoading` only as a temporary fallback when static `-javaagent`
  pathing is unavailable).
