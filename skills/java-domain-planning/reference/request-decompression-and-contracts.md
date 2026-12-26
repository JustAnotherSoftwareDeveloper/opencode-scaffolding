# Request Decompression And Contracts

Use this guide when a Java request compresses multiple architectural choices into a short
phrase, or when deciding what `planningContext.sharedContracts`, per-task `contracts`,
and `verification` must lock down.

## Decompressing Ambiguous Java Requests

Before slicing, clarify or record explicit assumptions (in `planningContext.assumptions`)
whenever a request uses broad shorthand:

- **"Make it production ready":** Unpack which layers are actually in scope — (a) domain
  boundary validation, JSpecify/NullAway, and exception/resource hardening
  (`java-style-guide`), (b) Hibernate `open-in-view=false`, HikariCP timeouts, Flyway
  migrations, and transactional boundaries (`java-architecture-guide`), (c) SLF4J JSON
  logging, Micrometer/OpenTelemetry trace propagation, and Actuator probes
  (`java-architecture-guide`), (d) multi-stage `eclipse-temurin:25-jre` layered
  `Dockerfile` and graceful `SIGTERM` drain (`java-architecture-guide`), (e) Maven
  Enforcer, Spotless, SBOM/CVE scanning (`java-tooling-guide`), or (f) Testcontainers 2.0,
  N+1 query-count assertions, and ArchUnit (`java-testing-guide`). Split distinct seams
  into ordered slices.
- **"Upgrade to Java 25 / Spring Boot 4":** Separate (1) JDK compilation, removed JDK 11
  modules (`JEP 320`), and `--add-opens` (`java-architecture-guide` + `java-tooling-guide`),
  (2) OpenRewrite `javax` → `jakarta` and Spring Boot / Hibernate / JUnit 6 migration
  (`java-architecture-guide` + `java-tooling-guide`), and (3) Jackson 2 → 3 (`tools.jackson`)
  customizers, `@MockitoBean` updates, and wire contract verification (`java-style-guide` +
  `java-testing-guide`).
- **"Enable virtual threads":** Confirm active JDK LTS first. On Java 21, audit
  `synchronized` pinning in JDBC/libraries via JFR `jdk.VirtualThreadPinned`; on Java 25
  (`JEP 491`), focus on HikariCP pool sizing, `connection-timeout`, `ScopedValue` over
  `ThreadLocal`, Micrometer Context Propagation, and timed `Semaphore` backpressure
  (`java-architecture-guide`).
- **"Fix slow or flaky tests":** Separate diagnosing Spring TestContext cache thrashing,
  `@DirtiesContext`, `@MockitoBean` permutations, per-class Testcontainers restarts,
  `@Transactional` HTTP visibility bugs, and `Thread.sleep` races (`java-testing-guide`)
  from fixing exposed production bugs (`java-style-guide`).
- **"Fix Hibernate / DB performance":** Separate diagnosing N+1 queries (`datasource-proxy`),
  missing `FetchType.LAZY` on `*ToOne`, `IDENTITY` blocking JDBC batching, `HHH90003004`
  in-memory pagination, and Hibernate 7 `StatelessSession.setJdbcBatchSize()`
  (`java-architecture-guide` + `java-testing-guide`) from Flyway index migrations
  (`CREATE INDEX CONCURRENTLY`, `lock_timeout`).
- **"Publish to Maven Central":** Separate local JAR/Javadoc/Consumer POM/clean-consumer
  verification (`java-tooling-guide`) from external Maven Central Portal publication
  (`central.sonatype.com`; require explicit release authorization and never target sunset
  OSSRH `oss.sonatype.org`).

## Six Distinct Artifact And Evidence Layers

Keep these layers distinct when specifying `verification` commands in task packets — a
green check at an earlier layer never proves a later layer:

1. **Build Manifest & Wrapper (`pom.xml`, `.mvn/`, `build.gradle.kts`, `libs.versions.toml`):**
   Declares `<maven.compiler.release>`, BOMs, plugin versions, and scopes. A manifest does
   not prove what JDK or Maven/Gradle binary actually executed.
2. **Dependency Resolution & Convergence (`mvn dependency:tree`, Enforcer, Gradle `verification-metadata.xml`):**
   Proves resolved transitive versions, absence of duplicate/zombie `javax` JARs, and a
   single SLF4J binding without bridge loops.
3. **Compilation, Null-Safety, & Formatting (`spotless:check`, `javac -Xlint:all -Werror`, Error Prone, NullAway):**
   Covers only compiled source sets and `@NullMarked` packages; compilation does not prove
   Spring bean wiring, Hibernate mappings, or Jackson 3 runtime serialization.
4. **Unit & Architecture Tests (`./mvnw test` Surefire `*Test`, ArchUnit, PITest):**
   Proves fast in-memory domain behavior and package dependency rules; mocks and unit
   tests hide SQL dialect, Flyway migration, Hibernate proxy/N+1, and Spring context bugs.
5. **Integration Tests & Coverage (`./mvnw verify` Failsafe `*IT`, Testcontainers 2.0, WireMock, JaCoCo `report-aggregate`):**
   Proves real PostgreSQL/Hibernate/Flyway/HTTP/messaging behavior and combined unit+IT
   branch coverage; remember `mvn integration-test` skips `verify` failure checks.
6. **Packaged Artifact & Clean Consumer / Container Smoke Test (layered JAR, `docker build`, isolated consumer POM):**
   Proves real JAR contents, Consumer POM transitive hygiene, `Automatic-Module-Name`,
   GraalVM native reflection metadata, and non-root container startup outside the build
   reactor.

## What Java Contracts Must Pin

Populate `planningContext.sharedContracts` and per-task `contracts` with concrete facts:

- **JDK & Build Toolchain:** Target Java LTS (`25`, `21`, or `17`), wrapper command
  (`./mvnw` or `./gradlew`), Maven 3.9/4.0 vs. Gradle 9, formatter (Spotless + Palantir or
  Google), and static analysis (Error Prone + NullAway `JSpecifyMode`).
- **Package & Module Boundaries:** Base package (`com.acme.<app>`), package-by-feature
  capabilities, package-private vs. public surface, `@NullMarked` `package-info.java`,
  multi-module Maven reactor layout, and ArchUnit/Spring Modulith rules.
- **Public API, Serialization, & DB Contracts:** JLS Ch. 13 binary compatibility rules,
  Jackson 3 (`tools.jackson`) vs. Jackson 2 DTOs, RFC 9457 `ProblemDetail` status codes,
  Hibernate entity ID strategy (`SEQUENCE`) & fetch rules (`LAZY`), and Flyway migration
  ordering/expand-contract invariants.
- **Testing & Packaging Invariants:** `*Test` vs. `*IT` naming, Spring TestContext reuse
  strategy (`@MockitoBean`, singleton Testcontainers 2.0 `@ServiceConnection`), `@{argLine}`
  JaCoCo + Mockito hygiene, and layered JAR / container entrypoint flags.
- **Runnable Verification Commands:** Exact repo-root wrapper commands (`./mvnw spotless:check`,
  `./mvnw test`, `./mvnw verify`, `docker build ...`) with explicit pass criteria.
