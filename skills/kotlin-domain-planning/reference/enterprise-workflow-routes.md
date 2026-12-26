# Enterprise Workflow Routes

Concrete vertical slice blueprints for Enterprise JVM Kotlin projects defaulting to
**Gradle 9+ Kotlin DSL, Kotlin 2.5+ (K2), Ktor 3.x, Exposed 1.x (`org.jetbrains.exposed.v1.*`),
Flyway, Clikt 5.x, and JUnit 5/AssertK/Turbine**, with first-class Spring Boot 4 and
Maven brownfield parity. Every slice assigns **`enterprise-kotlin-writer`** plus strictly
**1–2 passive documentation guides**.

## 1. Setting Up A New Enterprise JVM Kotlin Project (Greenfield)

1. **Slice 1 — Gradle 9 Scaffold, K2 Compiler, And Quality Gates:**
   - **Owner + Guides:** `enterprise-kotlin-writer` + `kotlin-tooling-guide`,
     `kotlin-enterprise-architecture-guide`
   - **Scope:** Initialize `./gradlew` (Gradle 9+ Kotlin DSL), `gradle/libs.versions.toml`,
     `build-logic` convention plugins (for multi-module), `kotlin { jvmToolchain(21/25) }`,
     K2 `compilerOptions` (`-Xjsr305=strict`, `-Xjspecify-annotations=strict`,
     `-Xconsistent-data-class-copy-visibility`), `ktfmt`/`ktlint`, `detekt` 1.23.x, Kover,
     package-by-feature layout, and a passing smoke test.
   - **Verification:** `./gradlew spotlessCheck detekt test` (or `ktlintCheck`) exits 0.
2. **Slice 2 — First Vertical Capability + Thin Adapter (when requested together):**
   - **Owner + Guides:** `enterprise-kotlin-writer` + `kotlin-enterprise-architecture-guide`,
     `kotlin-style-guide`
   - **Scope:** Implement domain models, sealed error outcomes, port interfaces, thin
     Ktor route or Clikt command, and fast JVM unit tests with fakes.

## 2. Building A Clikt 5.x CLI Application

1. **Slice 1 — Pure Domain Capability:**
   - **Owner + Guides:** `enterprise-kotlin-writer` + `kotlin-style-guide`,
     `kotlin-enterprise-architecture-guide`
   - **Scope:** CLI-free domain services, `@Serializable` output DTOs, injected `Clock`,
     and unit tests. Zero Clikt imports or `exitProcess` calls in domain packages.
2. **Slice 2 — Thin Clikt 5.x Adapter And Packaging:**
   - **Owner + Guides:** `enterprise-kotlin-writer` + `kotlin-enterprise-architecture-guide`,
     `kotlin-style-guide` (swap `kotlin-style-guide` for `kotlin-tooling-guide` when
     configuring Shadow JAR or GraalVM Native Image)
   - **Scope:** `CliktCommand` / `SuspendingCliktCommand` using Clikt 5 extension imports
     (`com.github.ajalt.clikt.core.main`), overridden `help(context: Context)`, `stdout`
     JSON vs. `stderr` diagnostics, `ProgramResult` exit codes, and `command.test(...)`
     tests.

## 3. Building A Ktor 3 / Spring Boot 4 Web Service Or Worker (With Docker)

1. **Slice 1 — Service Foundation, Config, Persistence, And Flyway Migrations:**
   - **Owner + Guides:** `enterprise-kotlin-writer` + `kotlin-enterprise-architecture-guide`,
     `kotlin-tooling-guide`
   - **Scope:** Typed fail-fast config, HikariCP pool, initial Flyway SQL migrations,
     Exposed 1.x (`org.jetbrains.exposed.v1.*`) or Spring Boot 4 + Hibernate 7
     (`kotlin-jpa`, `open-in-view=false`), and structured JSON logging + OTel/`MDCContext`.
2. **Slice 2 — Domain Capability And Repository Adapters:**
   - **Owner + Guides:** `enterprise-kotlin-writer` + `kotlin-style-guide`,
     `kotlin-enterprise-architecture-guide`
   - **Scope:** Feature domain logic, Exposed 1.x DSL tables/repositories (or proxy-safe
     non-data JPA `@Entity` classes), transaction boundaries, and fast unit tests with
     verified fakes.
3. **Slice 3 — Thin HTTP Routes / Background Workers And Security:**
   - **Owner + Guides:** `enterprise-kotlin-writer` + `kotlin-enterprise-architecture-guide`,
     `kotlin-style-guide`
   - **Scope:** Ktor 3 routes (`ContentNegotiation` + `StatusPages` RFC 9457 Problem
     Details + OAuth2 JWT + health probes) or Spring Boot 4 controllers, or idempotent
     Outbox/Kafka/ShedLock workers with bounded coroutine concurrency and `SIGTERM` drain.
4. **Slice 4 — Integration Test Harness And Multi-Stage Docker Build:**
   - **Owner + Guides:** `enterprise-kotlin-writer` + `kotlin-testing-guide`,
     `kotlin-enterprise-architecture-guide`
   - **Scope:** Testcontainers 2.0 Postgres + Flyway integration tests, Ktor
     `testApplication` / Spring `MockMvcTester`, WireMock 3 stubs, and non-root
     `eclipse-temurin` multi-stage `Dockerfile`.

## 4. Feature, Bugfix, Or Local Refactor

- **Single vertical slice (1–4 related files):** `enterprise-kotlin-writer` +
  `kotlin-style-guide` (add `kotlin-enterprise-architecture-guide` if altering DB schemas,
  HTTP contracts, or worker/runtime concurrency). Reproduce the defect in a failing test
  first on bugfixes.

## 5. Java-To-Kotlin Or Major Ecosystem Upgrades

Sequence major upgrades into independently green slices rather than one risky diff:

1. **Slice 1 — Build Toolchain, K2 Compiler, And Dependency Alignment:**
   - **Owner + Guides:** `enterprise-kotlin-writer` + `kotlin-tooling-guide`,
     `kotlin-enterprise-architecture-guide`
   - **Scope:** Align Gradle/Maven plugins, `compilerOptions`, JSpecify strict flags, and
     dependency versions while keeping existing tests passing.
2. **Slice 2 — Breaking API Migration (Exposed 0.x → 1.x, Clikt 4 → 5, Ktor 2 → 3, Boot 3 → 4):**
   - **Owner + Guides:** `enterprise-kotlin-writer` + `kotlin-enterprise-architecture-guide`,
     `kotlin-style-guide`
   - **Scope:** Apply verified package/API updates (`org.jetbrains.exposed.v1.*`, Clikt 5
     extension `main()`, Jackson 3 / `@MockitoBean`, or idiomatic Java-to-Kotlin cleanup).
3. **Slice 3 — Integration & Contract Verification:**
   - **Owner + Guides:** `enterprise-kotlin-writer` + `kotlin-testing-guide`

## 6. Expanding An Enterprise Test Suite

1. **Slice 1 — Test Infrastructure & Coverage:** `enterprise-kotlin-writer` +
   `kotlin-testing-guide`, `kotlin-tooling-guide` (Gradle `jvm-test-suite`, Kover,
   singleton Testcontainers 2.0, WireMock 3).
2. **Slice 2 — Suite Authoring:** `enterprise-kotlin-writer` + `kotlin-testing-guide`,
   `kotlin-style-guide` (verified fakes, `runTest` + Turbine, Konsist, N+1 checks,
   scoped PITest/JMH).

## 7. Tooling, CI, And Maven Central Library Publishing

1. **Slice 1 — Public API Surface & ABI Verification:** `enterprise-kotlin-writer` +
   `kotlin-tooling-guide`, `kotlin-style-guide` (`explicitApi()`, KGP `abiValidation` /
   `checkKotlinAbi`, KDoc on public APIs).
2. **Slice 2 — `com.vanniktech.maven.publish` & Clean Consumer Verification:**
   `enterprise-kotlin-writer` + `kotlin-tooling-guide` (`publishToMavenLocal` + isolated
   consumer check; require explicit release authorization before `publishToMavenCentral`).
