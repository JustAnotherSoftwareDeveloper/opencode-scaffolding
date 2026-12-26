# Dependency Governance And CI

Keep Kotlin dependency graphs minimal, aligned, and auditable across both Enterprise JVM
and Android repositories.

## Stdlib And `kotlinx`-First Selection Rubric

Before adding a third-party dependency, confirm the capability is not already covered by
Kotlin's standard library or official `kotlinx` libraries:

- Prefer Kotlin stdlib (`kotlin.collections`, `kotlin.text`, `kotlin.io`, `kotlin.time`
  including `Instant`/`Clock` on Kotlin 2.3+) over Guava or Apache Commons utility bags.
- Prefer `kotlinx.serialization` over reflection-heavy JSON serializers unless an existing
  Spring Boot / Enterprise service standardizes on Jackson 3.
- Prefer `kotlinx.coroutines` (`Flow`, `Channel`, structured concurrency) over RxJava or
  Reactor in greenfield Kotlin code.
- Reject Lombok in Kotlin modules (Kotlin `data class`, default arguments, and
  delegation replace it natively and Lombok clashes with Kotlin compilation).

## BOM Alignment And Dependency Scoping

- **Import BOMs via `platform(...)`:** Align multi-artifact suites using
  `implementation(platform(libs.ktor.bom))`, `implementation(platform(libs.compose.bom))`,
  `implementation(platform(libs.spring.boot.dependencies))`, or
  `implementation(platform(libs.okhttp.bom))` so transitive coordinates never drift.
- **Default to `implementation`, expose `api` intentionally:** Use `api(...)` only in
  library or `:core:*` modules when types from that dependency appear in the module's
  public signatures. Overusing `api` leaks transitive types and forces unnecessary
  downstream recompilation.
- **Use `compileOnly` and `runtimeOnly` accurately:** Put JDBC drivers, Flyway database
  dialects, and SLF4J/Logback backends on `runtimeOnly`; put annotation-only or
  container-provided dependencies on `compileOnly`.
- **Prevent logging bridge conflicts:** Exclude stray `commons-logging`, legacy `log4j`,
  or duplicate SLF4J bindings (`slf4j-simple` vs. `logback-classic`) in dependency
  configurations.

## Supply-Chain Verification And Coverage

- **Gradle Dependency Verification:** For security-sensitive repositories, commit
  `gradle/verification-metadata.xml` (`./gradlew --write-verification-metadata sha256`)
  so CI rejects tampered transitive artifacts.
- **Kover for Kotlin coverage:** Use `org.jetbrains.kotlinx.kover` instead of JaCoCo for
  pure Kotlin projects — Kover handles Kotlin inline functions, coroutines state machines,
  and `@JvmInline value class` bytecode accurately. Wire `./gradlew koverVerify` into CI
  with module-appropriate branch/line floors (preserve JaCoCo in mixed Java+Kotlin repos
  where JaCoCo is already aggregated).

## GitHub Actions CI Pipeline

- Use `actions/setup-java` with the project's exact JDK distribution/version and
  `gradle/actions/setup-gradle` (which manages Gradle User Home, Configuration Cache,
  and wrapper validation cleanly).
- Validate the committed Gradle wrapper JAR with `gradle/actions/wrapper-validation` so
  PRs cannot tamper with `gradle-wrapper.jar`.
- Order CI jobs from fast feedback to expensive checks:
  1. Formatting & static analysis (`spotlessCheck` / `ktlintCheck`, `detekt`, Android `lintDebug`).
  2. Unit & ABI checks (`test` / `testDebugUnitTest`, `checkKotlinAbi`, `koverVerify`).
  3. Integration, screenshot, container, or device checks (Testcontainers,
     `validateDebugScreenshotTest`, GMD, release packaging).
