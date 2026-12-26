---
name: kotlin-testing-guide
description: "Use as passive guidance for Kotlin test suite architecture across Enterprise JVM and Android: JUnit 5/Kotest 6, kotlinx-coroutines-test and Turbine, Kover/Konsist, Ktor/Spring/Testcontainers/WireMock/PITest/JMH, and Android Robolectric, Compose UI, Screenshot, GMD, and Macrobenchmark testing."
selection:
  role: reference
  tags:
    actions: [architect Kotlin tests, design coroutine tests, configure Ktor or Spring tests, configure Testcontainers, configure Android tests, configure screenshot tests]
    inputs: [Kotlin test suite, Android test suite, integration test requirements, coverage config]
    outputs: [Kotlin test suite architecture guidance]
    topics: [JUnit 5, Kotest 6, AssertK, kotlinx-coroutines-test, Turbine, Kover, Konsist, Testcontainers, Robolectric, Compose UI tests, Screenshot testing, GMD]
    environments: [Kotlin JVM service, Kotlin CLI, Kotlin library, Android Kotlin app, Android AAR library]
    constraints: [passive reference, Kotlin-only scope, preserve existing suite conventions unless migrating]
  use_when:
    - "architecting Kotlin test suites, coroutine/Flow tests, Ktor/Spring/Testcontainers, Robolectric, Compose UI, or GMD tests"
  not_for:
    - "code-level test readability, AssertK snippets, or single-test craft (use kotlin-style-guide)"
    - "Gradle, Maven, detekt, AGP 9.0, KSP2, or release packaging config (use kotlin-tooling-guide)"
    - "production Ktor/Spring/Exposed architecture (use kotlin-enterprise-architecture-guide)"
    - "production Android Compose/Navigation 3/Room/Hilt architecture (use kotlin-android-architecture-guide)"
    - "pure Java test suites (use java-testing-guide) or KMP iOS/JS/Wasm test targets"
  supports: [enterprise-kotlin-writer, android-kotlin-writer]
class: documentation
---

# Kotlin Testing Guide

Passive architectural reference for designing fast, deterministic, high-signal Kotlin
test suites across **Enterprise JVM Kotlin** and **Android Kotlin**.

Preserve an existing repository's test runner (`JUnit 5/6` vs. `Kotest 6`), assertion
library, and screenshot/device harness unless migration is requested. Default greenfield
suites to **JUnit 5 + AssertK + `kotlinx-coroutines-test` + Cash App `Turbine`** (with
first-class **Kotest 6** parity) and **Kover** coverage. For code-level test craft (AAA
naming, AssertK idioms, verified fakes), load `kotlin-style-guide` and consult
`kotlin-style-guide -> reference/testing-best-practices.md`.

## Shared Testing References

- [Test Architecture And Layers](reference/test-architecture-and-layers.md) — Test
  layering across unit/integration/UI tiers, JUnit 5/6 vs. Kotest 6, `AssertK`/
  `kotlin.test`, verified fakes over `MockK` sprawl, and Gradle `jvm-test-suite`.
- [Coroutines And Flow Testing](reference/coroutines-and-flow-testing.md) —
  `kotlinx-coroutines-test` (`runTest`, `StandardTestDispatcher` vs.
  `UnconfinedTestDispatcher`, `backgroundScope`, virtual time) and Cash App `Turbine`
  `Flow.test` patterns.
- [Fixtures, Factories, And Property Testing](reference/fixtures-factories-and-property-testing.md) —
  Kotlin default-arg builders, fake `kotlin.time.Clock`, `@TempDir`, Kotest property
  testing (`checkAll` / `Arb`), and flaky-test isolation.
- [Coverage, Architecture, And CI](reference/coverage-arch-and-ci.md) — **Kover**
  Kotlin-native branch/line verification, **Konsist** / ArchUnit fitness tests, and fast
  vs. slow CI suite partitioning.

## Enterprise JVM References

- [Enterprise Spring And Ktor Testing](reference/enterprise-spring-and-ktor-testing.md) —
  Ktor 3 `testApplication` in-process routes and client mocks, plus Spring Boot 4
  TestContext cache discipline, `@MockitoBean`, `MockMvcTester`, and `RestTestClient`.
- [Enterprise Databases, Wire, And CLI](reference/enterprise-databases-wire-and-cli.md) —
  Testcontainers 2.0 with real Postgres, Exposed 1.x / Flyway and Hibernate N+1 checks,
  WireMock 3 / Pact contract tests, and Clikt 5 `command.test(...)` suites.
- [Enterprise Mutation And Benchmarks](reference/enterprise-mutation-and-benchmarks.md) —
  Scoped PITest mutation testing and `kotlinx-benchmark` / JMH microbenchmark hygiene.

## Android References

- [Android Unit, Robolectric, And ViewModel](reference/android-unit-robolectric-and-viewmodel.md) —
  `MainDispatcherExtension` / `MainDispatcherRule`, `ViewModel` + `StateFlow` + Turbine
  tests, Robolectric JVM tests, Room in-memory & migration tests, DataStore, WorkManager,
  and Hilt/Metro test doubles.
- [Android Compose UI And Semantics](reference/android-compose-ui-and-semantics.md) —
  `createComposeRule` / `createAndroidComposeRule`, semantics-first queries, accessibility
  assertions, and Navigation 3 UI flow verification.
- [Android Screenshot Testing](reference/android-screenshot-testing.md) — Compose
  Preview Screenshot Testing on AGP 9.0–9.4 (`com.android.compose.screenshot`,
  `@PreviewTest`, `screenshotTest`) and AGP 9.5+ native test suites, plus Roborazzi and
  Paparazzi golden-image CI hygiene.
- [Android Instrumented, GMD, And Macrobenchmark](reference/android-instrumented-gmd-and-macrobenchmark.md) —
  AndroidJUnitRunner, Gradle Managed Devices (GMD) reproducible CI execution,
  Macrobenchmark startup/frame-timing metrics, and Baseline Profile verification.
