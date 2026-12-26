---
name: kotlin-domain-planning
description: "Use as a passive planning router for Enterprise JVM Kotlin and Android Kotlin projects: maps workflows across services, CLIs, libraries, Compose/AGP 9 apps, and full-stack Kotlin monorepos to vertical slices, contracts, operational owners, and passive Kotlin guides."
selection:
  role: reference
  tags:
    actions: [plan Kotlin project, plan Android project, route Kotlin workflow, slice Kotlin tasks]
    inputs: [Kotlin project request, Android app request, full-stack Kotlin monorepo request, Kotlin migration request]
    outputs: [Kotlin workflow route, Kotlin slice plan, skill assignments]
    topics: [Enterprise JVM Kotlin, Android Kotlin, Gradle 9, Ktor 3, Exposed 1, AGP 9, Jetpack Compose, skill routing]
    environments: [Kotlin JVM service, Kotlin CLI, Kotlin library, Android Kotlin app, full-stack Kotlin monorepo]
    constraints: [passive planning reference, Kotlin JVM and Android scope, no side effects]
  use_when:
    - "planning, decomposing, or architecting work in an Enterprise JVM Kotlin or Android Kotlin project"
  not_for:
    - "editing Kotlin files, running Gradle or Maven commands, or writing OpenCode repo scripts"
    - "Kotlin Multiplatform iOS/JS/Wasm expect/actual planning, pure Java projects (use java-domain-planning), or Java-only Android"
  supports: [breakdown-tasks, plan-writer, proposal]
class: planning
---

# Kotlin Domain Planning Router

Passive multi-branch workflow router for planning and decomposing work across **Enterprise
JVM Kotlin** services, CLIs, workers, pure JVM libraries, **Android Kotlin** applications
and AAR libraries, and **full-stack Kotlin monorepos** sharing JVM modules. Pair this
router with `task-contract` for generic vertical slicing and with
`planning-pipeline-architecture` for upstream stage selection.

Scope covers Kotlin 2.x (K2) on JVM and Android. Kotlin Multiplatform (KMP iOS/JS/Wasm
targets), pure Java projects (`java-domain-planning`), legacy Java-only Android, and
OpenCode repo helper scripts under `scripts/` (`skill-script-*-writer`) are out of scope.

## Branch Selection And 8-Skill Family Map

Assign every Kotlin execution slice to **strictly 1 operational owner plus 1–3 passive
documentation guides** (obeying the 0–3 documentation cap in `task-contract`):

- **Enterprise JVM Operational Owner — `enterprise-kotlin-writer` (`operation`):** Owns
  user Kotlin JVM services, Clikt CLIs, workers, Docker builds, Maven Central libraries,
  and standalone pure Kotlin JVM libraries.
- **Android Operational Owner — `android-kotlin-writer` (`operation`):** Owns modern
  Kotlin Android apps, `:feature:*` / `:core:*` modules (including pure Kotlin JVM
  `:core:domain` modules inside an Android Gradle build), and Android AAR libraries.
- **Shared Core Documentation Guides (valid with either owner):**
  - `kotlin-style-guide` (`documentation`) — Code-level Kotlin 2.x/K2 craft, coroutines/
    Flow, `CancellationException` safety, JVM/JPA interop style, Compose `@Composable`/
    `Modifier` style, code-level `runTest`/Turbine/AssertK craft, and anti-LLM-slop rules.
  - `kotlin-tooling-guide` (`documentation`) — Gradle 9+ Kotlin DSL, `libs.versions.toml`,
    `build-logic`, K2/ABI checks, `ktfmt`/`ktlint`/`detekt`/Kover, Maven brownfield parity,
    Maven Central (`com.vanniktech.maven.publish`), and Android AGP 9.0+/KSP2/R8/signing.
  - `kotlin-testing-guide` (`documentation`) — JUnit 5/Kotest 6, `runTest` + Turbine,
    Kover/Konsist, Ktor/Spring/Testcontainers/WireMock/Clikt/PITest/JMH, plus Android
    Robolectric, ViewModel, Compose UI, Screenshot (AGP 9.0–9.4 & 9.5+), GMD, and
    Macrobenchmark suites.
- **Branched Architecture Guides (strictly branch-specific):**
  - `kotlin-enterprise-architecture-guide` (`documentation`, `enterprise-kotlin-writer`
    only) — Modular monoliths, Clikt 5.x CLIs, Ktor 3 + Exposed 1.x + Flyway, Spring Boot
    4 + Hibernate 7, workers, Coroutines vs. Virtual Threads, OTel/`MDCContext`, Docker,
    and Java-to-Kotlin / major-version migrations.
  - `kotlin-android-architecture-guide` (`documentation`, `android-kotlin-writer` only) —
    *Now in Android* layers, Compose UDF/`ViewModel`/`StateFlow`, Navigation 3 + adaptive
    panes, Hilt + KSP2 / Metro / Koin, Room + DataStore offline-first, networking,
    WorkManager + `SavedStateHandle`, security/Keystore, and Baseline Profiles.

For **full-stack Kotlin monorepos** (for example, Ktor 3 backend + shared JVM contract
module + Android app), slice shared JVM contracts and backend work onto
`enterprise-kotlin-writer` and Android app work onto `android-kotlin-writer` with an
explicit wire/schema handoff between slices.

## Quick Workflow Routing

### Enterprise JVM Routes (`enterprise-kotlin-writer`)

- **New Kotlin JVM project scaffold:** `kotlin-tooling-guide` + `kotlin-enterprise-architecture-guide`
- **Clikt 5.x CLI application:** `kotlin-enterprise-architecture-guide` + `kotlin-style-guide`
  (swap in `kotlin-tooling-guide` for packaging / GraalVM Native Image slices)
- **Ktor 3 / Spring Boot 4 web service or worker (with Docker):**
  `kotlin-enterprise-architecture-guide` + `kotlin-style-guide` (swap in
  `kotlin-testing-guide` on Testcontainers/contract slices)
- **Feature, bugfix, or refactor:** `kotlin-style-guide` (add
  `kotlin-enterprise-architecture-guide` when altering persistence, APIs, or concurrency seams)
- **Java-to-Kotlin or major upgrade (Exposed 1.x, Clikt 5, Boot 4, K2):**
  `kotlin-enterprise-architecture-guide` + `kotlin-tooling-guide`
- **Enterprise test suite expansion:** `kotlin-testing-guide` + `kotlin-style-guide`
- **Tooling, detekt/Kover, CI, or Maven Central library release:** `kotlin-tooling-guide`
  (add `kotlin-style-guide` when defining public `explicitApi()` / ABI contracts)

### Android Routes (`android-kotlin-writer`)

- **New AGP 9.0+ Android app scaffold:** `kotlin-tooling-guide` + `kotlin-android-architecture-guide`
- **Compose feature screen + Navigation 3 + ViewModel/UDF:**
  `kotlin-android-architecture-guide` + `kotlin-style-guide`
- **Offline-first Room / DataStore / WorkManager / DI wiring:**
  `kotlin-android-architecture-guide` + `kotlin-style-guide` (swap in
  `kotlin-tooling-guide` for KSP2/Room schema plugin setup)
- **Android bugfix or local Compose/ViewModel refactor:** `kotlin-style-guide` (add
  `kotlin-android-architecture-guide` when modifying navigation, DI, or persistence seams)
- **Android test suite (Robolectric, Compose UI, Screenshot, GMD, Macrobenchmark):**
  `kotlin-testing-guide` + `kotlin-style-guide`
- **AGP 9.0 / KSP2 upgrade, R8 Full Mode, Baseline Profiles, or AAR release:**
  `kotlin-tooling-guide` (add `kotlin-android-architecture-guide` for Baseline Profile
  user journeys)

## Default Precedence And Layout Posture

- **Brownfield first:** Preserve an existing repository's build tool (`./gradlew` vs.
  `./mvnw`), Kotlin floor, framework (Spring Boot 3.x/4.x, Ktor 2/3, Exposed 0.x/1.x,
  AGP 8.x vs. 9.0+, Navigation 2 vs. 3, XML Views vs. Compose, Koin/Metro vs. Hilt), and
  test runner (JUnit vs. Kotest) unless migration is explicitly requested.
- **Enterprise JVM greenfield default:** Gradle 9+ Kotlin DSL (`./gradlew`) + Kotlin 2.5+
  (K2) + **Ktor 3.x + Exposed 1.x (`org.jetbrains.exposed.v1.*`) + Flyway +
  `kotlinx.serialization` + Clikt 5.x** + `com.vanniktech.maven.publish` (`0.37+`) +
  JUnit 5/AssertK/`kotlinx-coroutines-test`/Turbine/Testcontainers 2.0 + Kover.
- **Android greenfield default:** **AGP 9.0+ built-in Kotlin** (no `kotlin-android`) +
  Gradle 9.1+ (`./gradlew`) + **KSP2** + **Jetpack Compose (Strong Skipping) + Navigation
  3 + *Now in Android* layers + Hilt + KSP2 + Room/DataStore/WorkManager + R8 Full Mode +
  Baseline Profiles** + JUnit 5/AssertK/`kotlinx-coroutines-test`/Turbine + Compose
  Preview Screenshot Testing.

## Reference Files

- [Enterprise Workflow Routes](reference/enterprise-workflow-routes.md) — Concrete
  vertical slice blueprints, guide pairs, and verification commands for Enterprise JVM
  Kotlin services, CLIs, upgrades, tests, tooling, and libraries.
- [Android Workflow Routes](reference/android-workflow-routes.md) — Concrete vertical
  slice blueprints, guide pairs, and verification commands for Android apps, Compose/Nav3
  features, offline-first data layers, testing, R8/Baseline Profiles, and AAR releases.
- [Request Decompression And Contracts](reference/request-decompression-and-contracts.md) —
  Unpacking ambiguous Kotlin/Android requests, full-stack monorepo slicing, six
  artifact/evidence layers per branch, and required `sharedContracts` fields.
