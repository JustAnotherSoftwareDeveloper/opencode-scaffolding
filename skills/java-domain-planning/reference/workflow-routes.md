# Java Workflow Routes

Concrete slice blueprints for common enterprise Java workflows across Maven-first
greenfield projects (Java 25 LTS, Spring Boot 4, Hibernate 7) and brownfield Maven/Gradle
estates. Apply these patterns alongside `task-contract` (generic vertical slicing,
`dependencies`, and `skills[]` rules). Every slice assigns `enterprise-java-writer` plus
1–2 passive guides.

## 1. Setting Up A New Java Project (Greenfield)

Use when bootstrapping a new Java application, service, CLI, or library from scratch.

1. **Slice 1 — Project Scaffold, Maven Toolchain, And Quality Gates:**
   - **Guides:** `java-tooling-guide`, `java-architecture-guide`
   - **Scope:** Initialize `pom.xml` (and parent/module layout for multi-module repos) with
     `./mvnw` wrapper, `<maven.compiler.release>25</maven.compiler.release>`, strict
     `javac` (`-Xlint:all`, `-Werror`, `-parameters`), `maven-enforcer-plugin`, JSpecify
     1.0 + Error Prone + NullAway (`JSpecifyMode=true`, `OnlyNullMarked=true`) +
     `.mvn/jvm.config`, `spotless-maven-plugin` (Palantir Java Format), Surefire `*Test` +
     Failsafe `*IT` + JaCoCo `@{argLine}` + Mockito `-javaagent`, base
     `src/main/java/<base.pkg>/` with `package-info.java` (`@NullMarked`), smoke test, and
     optional CI / multi-stage `Dockerfile`.
   - **Verification:** `./mvnw spotless:check verify` exits 0 with verified Java 25
     toolchain and zero Error Prone/NullAway warnings.
2. **Slice 2 — First Vertical Capability + Adapter (if requested in the same effort):**
   - **Guides:** `java-architecture-guide`, `java-style-guide`
   - **Scope:** Implement the initial package-by-feature capability (`<base.pkg>.<cap>`),
     package-private internals, domain records/sealed types, thin adapter (controller or
     Picocli command), and unit + ArchUnit tests.

## 2. Building A CLI Application

Use when creating a new Java CLI or expanding command surfaces.

1. **Slice 1 — Pure Domain Capability (`<base.pkg>.<capability>`):**
   - **Guides:** `java-style-guide`, `java-architecture-guide`
   - **Scope:** CLI-free domain records, sealed result/error models, service logic, and
     fast JUnit 6 + AssertJ unit tests. Zero Picocli imports or `System.exit()` calls in
     domain packages.
   - **Shared contract to pin:** Public service methods, domain exceptions/results, and
     JSON output record schemas.
2. **Slice 2 — Thin Picocli Adapter + Native/Distribution Surface:**
   - **Guides:** `java-architecture-guide`, `java-style-guide` (swap in
     `java-tooling-guide` when configuring `picocli-codegen`, GraalVM Native Image
     `--no-fallback`, `jlink`, or JReleaser)
   - **Scope:** Thin Picocli commands exporting testable `CommandLine.execute()`,
     `IExecutionExceptionHandler`, pure JSON `stdout` vs. `stderr` diagnostics, `NO_COLOR`/
     TTY handling, `System.exit()` confined to `main`, plus in-process and subprocess CLI
     integration tests.
   - **Verification:** `./mvnw spotless:check verify` plus executed `--help` / JSON output
     smoke check.

## 3. Building A Web Service, API, Or Background Worker (With Docker)

Use when standing up or extending a Spring Boot 4 (or 3.5 / Jakarta EE / Quarkus /
Micronaut) service, Hibernate 7 / Flyway layer, messaging worker, or containerized build.

1. **Slice 1 — Service Foundation, Config, Persistence, And Migrations:**
   - **Guides:** `java-architecture-guide`, `java-tooling-guide`
   - **Scope:** Fail-fast `@ConfigurationProperties` records with `@Validated`, HikariCP
     configuration (tight pool + explicit `connection-timeout`), `spring.jpa.open-in-view=false`,
     initial Flyway SQL migration committed under `src/main/resources/db/migration/`, and
     SLF4J 2.x + structured JSON logging + Micrometer/OpenTelemetry setup.
2. **Slice 2 — Domain Capability, Hibernate 7 Entities, And Repositories:**
   - **Guides:** `java-style-guide`, `java-architecture-guide`
   - **Scope:** Package-by-feature capability, proxy-safe Hibernate `@Entity` classes
     (`SEQUENCE` IDs, explicit `*ToOne(fetch = LAZY)`, business-key or proxy-safe
     `equals`/`hashCode`), Spring Data JPA repositories with DTO `record` projections /
     `@EntityGraph`, transactional service boundaries, and fast unit tests using verified
     fakes.
3. **Slice 3 — Thin HTTP / Worker Adapter And Security:**
   - **Guides:** `java-architecture-guide`, `java-style-guide`
   - **Scope:** Thin `@RestController` with record DTOs + `@Valid`, Jackson 3 `JsonMapper`
     hygiene, RFC 9457 `ProblemDetail` (`@RestControllerAdvice`), stateless
     `SecurityFilterChain`, Actuator liveness/readiness + `server.shutdown=graceful`, or
     outbox/Kafka/ShedLock background consumers with idempotency and DLTs.
4. **Slice 4 — Integration Test Harness And Production Docker Build:**
   - **Guides:** `java-testing-guide`, `java-architecture-guide`
   - **Scope:** Testcontainers 2.0 PostgreSQL (`@ServiceConnection` + singleton container)
     + Flyway + Hibernate `*IT` suite with `datasource-proxy` N+1 query-count assertions,
     WireMock 3 outbound stubs, `MockMvcTester`/`RestTestClient` tests, and multi-stage
     `eclipse-temurin:25-jre` `Dockerfile` (`-Djarmode=tools extract --layers --launcher`,
     non-root `USER`, `-XX:MaxRAMPercentage=75.0`, `-XX:+CompactObjectHeaders`).

## 4. Adding Or Modifying Functionality (Feature, Bugfix, Refactor)

Use for routine feature work, bugfixes, or local refactors in an existing Java repo.

- **Default to one cohesive vertical slice** when changes stay within 1–4 related classes
  in one capability package and share one test run:
  - **Guides:** `java-style-guide` (add `java-architecture-guide` when changing Hibernate
    mappings, `@Transactional` seams, Flyway SQL, security rules, or public binary APIs).
  - **Scope:** Update production classes + coupled unit/regression tests (reproducing the
    defect first on bugfixes) while preserving JLS Ch. 13 binary/source compatibility.
- **Split along natural Java seams** when a feature spans schema, domain, and transport:
  1. Lock shared contracts (Flyway SQL, DTO records, service interfaces, `ProblemDetail`
     codes).
  2. Implement domain/Hibernate capability + unit tests first.
  3. Wire thin HTTP/CLI/worker adapters + Testcontainers `*IT` tests second.

## 5. Upgrading A Legacy Java Estate (Java 8/11/17, Jakarta, Boot 3 → 4)

Never combine a JDK jump, `javax` → `jakarta` rename, and Spring Boot major upgrade in
one unverified diff. Sequence into verifiable slices:

1. **Slice 1 — Inventory, JDK Upgrade, And Removed-Module Remediation:**
   - **Guides:** `java-architecture-guide`, `java-tooling-guide`
   - **Scope:** Audit `mvn dependency:tree` for zombie JARs and SLF4J bridge loops, bump
     JDK/compiler release, add explicit Jakarta replacements for `JEP 320` removed modules
     (JAXB/JAX-WS/JAF), resolve `--add-opens`, and get existing tests green before
     changing frameworks.
2. **Slice 2 — Automated Namespace / Framework Migration (OpenRewrite):**
   - **Guides:** `java-architecture-guide`, `java-tooling-guide`
   - **Scope:** Run type-aware OpenRewrite recipes (`javax` → `jakarta` without touching
     JDK `javax.crypto`/`javax.sql`/`javax.net`), upgrade Spring Boot / Hibernate / JUnit,
     and migrate `@MockBean` → `@MockitoBean`.
3. **Slice 3 — Jackson 2 → 3 & Source Modernization:**
   - **Guides:** `java-style-guide`, `java-testing-guide`
   - **Scope:** Migrate custom serializers/mappers to `tools.jackson` (or wire temporary
     `spring-boot-jackson2` stop-gap), verify wire snapshot contracts, and ratchet
     Spotless/NullAway.

## 6. Architecting Or Expanding A Test Suite

Use when building a test harness, eliminating Spring context thrashing, adding
Testcontainers/WireMock/ArchUnit/PITest, or fixing JaCoCo aggregation.

1. **Slice 1 — Test Harness, Context Caching, And Coverage Infrastructure:**
   - **Guides:** `java-testing-guide`, `java-tooling-guide` (when editing Maven Surefire/
     Failsafe/JaCoCo `@{argLine}`, `coverage-report` aggregator module, or Gradle
     `jvm-test-suite`)
   - **Scope:** Separate `*Test` vs. `*IT`, configure Mockito static `-javaagent` +
     `@{argLine}`, consolidate Spring TestContext keys, wire singleton Testcontainers 2.0
     + `@ServiceConnection`, WireMock 3 `.dynamicPort()`, and `datasource-proxy`.
2. **Slice 2 — Suite Authoring (Unit, Slice, Integration, ArchUnit, Contract, PITest):**
   - **Guides:** `java-testing-guide`, `java-style-guide`
   - **Scope:** Verified fakes, `MockMvcTester`/`RestTestClient`, Hibernate N+1 query-count
     assertions, ArchUnit (`FreezingArchRule` for brownfield), contract tests, and
     unit-scoped PITest configuration.

## 7. Managing Dependencies, Quality Tooling, Or CI Gates

Use for BOM updates, Maven/Gradle hygiene, Error Prone + NullAway rollout, Spotless
ratcheting, or CI pipelines. Separate linter/nullability ratcheting from unrelated feature
diffs.

- **Guides:** `java-tooling-guide` (add `java-style-guide` when also annotating packages
  with `@NullMarked`/`@Nullable` or fixing newly surfaced Error Prone diagnostics).
- **Sequencing rule:** Update `pom.xml`/BOMs (or `libs.versions.toml`), confirm enforcer
  rules + dependency-tree convergence + clean build + tests **before** feature slices
  consume the new dependency.

## 8. Packaging And Distributing A JVM Library

Use when preparing a reusable Java library for Maven Central Portal or an internal repo.

1. **Slice 1 — Public API Surface, Compatibility, And Build Metadata:**
   - **Guides:** `java-tooling-guide`, `java-style-guide`
   - **Scope:** Minimize public surface (`final`/package-private internals), verify JLS Ch.
     13 binary compatibility, add `Automatic-Module-Name` (or `module-info.java`),
     reproducible build `outputTimestamp`, `sources` + `javadoc` JARs, clean Consumer POM
     (Maven 4 or `flatten-maven-plugin`) / Gradle Module Metadata, and optional BOM.
2. **Slice 2 — Clean Consumer Verification And Maven Central Portal Pipeline:**
   - **Guides:** `java-tooling-guide`
   - **Scope:** Publish to local repo (`./mvnw install`), resolve and compile/run an
     isolated consumer project outside the workspace (checking transitive leakage and
     JPMS/JSpecify annotations), and configure `central-publishing-maven-plugin` or
     JReleaser targeting `central.sonatype.com` (never sunset OSSRH) with GPG/OIDC.
