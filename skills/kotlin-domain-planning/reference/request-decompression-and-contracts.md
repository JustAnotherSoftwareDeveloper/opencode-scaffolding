# Request Decompression And Contracts

Use this reference when a Kotlin or Android request compresses multiple architectural
decisions into shorthand, when slicing a full-stack Kotlin monorepo, or when authoring
`planningContext.sharedContracts`, per-task `contracts`, and `verification` entries.

## Decompressing Ambiguous Requests

Clarify or record explicit assumptions before slicing whenever a request uses broad
shorthand:

- **"Build a Kotlin backend + Android app" (Full-Stack Kotlin Monorepo):**
  1. Lock shared wire contracts first (OpenAPI schema or shared pure Kotlin JVM
     `:shared-contracts` `@Serializable` DTO module — NOT KMP iOS/JS/Wasm unless
     explicitly scoped later).
  2. Assign shared JVM module + Ktor 3/Exposed 1.x backend slices to
     **`enterprise-kotlin-writer`** (`kotlin-enterprise-architecture-guide` +
     `kotlin-style-guide` / `kotlin-tooling-guide`).
  3. Assign Android app slices (`:app`, `:feature:*`, `:core:*`) to
     **`android-kotlin-writer`** (`kotlin-android-architecture-guide` +
     `kotlin-style-guide` / `kotlin-tooling-guide`) depending on the published wire
     contract handoff.
  4. Never merge backend Docker/Testcontainers verification and Android AGP/Robolectric
     verification into one mixed-owner task packet.
- **"Make our Kotlin service production ready":** Unpack into ordered slices covering
  (a) K2 strict nullability + `CancellationException`/error hardening (`kotlin-style-guide`),
  (b) Exposed 1.x/Hibernate pool sizing + Flyway migrations + RFC 9457 Problem Details +
  OTel/`MDCContext` + multi-stage `Dockerfile` (`kotlin-enterprise-architecture-guide`),
  (c) `ktfmt`/`detekt`/Kover CI gates (`kotlin-tooling-guide`), and (d) Testcontainers 2.0
  + WireMock (`kotlin-testing-guide`).
- **"Modernize our Android app":** Separate (1) AGP 9.0+ built-in Kotlin + Gradle 9.1+ +
  KSP2 migration (`kotlin-tooling-guide`), (2) Compose + Navigation 3 + Hilt/Room
  screen-by-screen modernization (`kotlin-android-architecture-guide` + `kotlin-style-guide`),
  and (3) Robolectric + Compose UI + Screenshot + GMD test expansion (`kotlin-testing-guide`).
- **"Fix slow Android startup / janky scrolling":** Separate Compose stability/
  `LazyColumn` keys/`derivedStateOf` fixes (`kotlin-android-architecture-guide` +
  `kotlin-style-guide`) from R8 Full Mode + Baseline Profile + Macrobenchmark verification
  (`kotlin-tooling-guide` + `kotlin-testing-guide`).
- **"Publish library / ship release":** Always split local artifact, ABI
  (`checkKotlinAbi`), and clean-consumer verification from external Maven Central Portal
  or Google Play publication (which requires explicit release authorization).

## Six Distinct Artifact And Evidence Layers Per Branch

A green check at an earlier layer never proves a later layer — specify the exact layer in
each task's `verification` field:

### Enterprise JVM Evidence Layers

1. **Manifest & Wrapper (`settings.gradle.kts`, `build.gradle.kts`, `libs.versions.toml`, `pom.xml`):**
   Declares toolchains and dependencies; does not prove runtime JDK or resolved graph.
2. **Formatting & Static Analysis (`./gradlew spotlessCheck detekt` or `ktlintCheck`):**
   Proves style and AST rules; does not prove runtime wiring or SQL validity.
3. **Compilation & Binary ABI (`./gradlew compileKotlin checkKotlinAbi`):**
   Proves K2 types, JSpecify nullability, and public `.api` stability.
4. **Unit & Architecture Tests (`./gradlew test` — JUnit/Kotest, `runTest`, Turbine, Konsist):**
   Proves pure domain and coroutine logic with fakes; hides real Postgres/Flyway/HTTP bugs.
5. **Integration & Coverage (`./gradlew integrationTest koverVerify` / `./mvnw verify`):**
   Proves Testcontainers 2.0 Postgres + Exposed/Hibernate + Flyway + WireMock + Kover.
6. **Packaged Artifact & Container (`installDist`/`bootJar`, `docker build`, `publishToMavenLocal` + clean consumer):**
   Proves fat/layered JAR integrity, service-file merging, and non-root container startup.

### Android Evidence Layers

1. **Manifest & AGP Config (`libs.versions.toml`, `build-logic/`, `AndroidManifest.xml`, Room schemas):**
   Declares AGP 9.0+ built-in Kotlin, KSP2, and permissions; does not prove compilation.
2. **Formatting, Static Analysis, & Android Lint (`./gradlew ktlintCheck detekt lintDebug`):**
   Proves Kotlin/Compose style, detekt rules, and Android platform API lint checks.
3. **Compilation, KSP2 Codegen, & AAR ABI (`./gradlew compileDebugKotlin checkKotlinAbi`):**
   Proves K2 types, Hilt/Room KSP2 generation, Compose Compiler, and library ABI.
4. **Local JVM, Robolectric, & Compose Unit Tests (`./gradlew testDebugUnitTest koverVerify`):**
   Proves domain, `ViewModel` + Turbine, Robolectric, Room in-memory, and stateless Compose tests.
5. **Visual Regression & Release Shrinking (`./gradlew validateDebugScreenshotTest assembleRelease`):**
   Proves golden UI layout parity and R8 Full Mode minification/keep-rule survival.
6. **Instrumented Device & Performance (`./gradlew <gmd>DebugAndroidTest`, `:benchmarks` Macrobenchmark):**
   Proves real ART/SQLite/Keystore/process-death behavior and Baseline Profile startup gains
   (report `PARTIAL` honestly in headless environments without KVM/emulator).

## What Kotlin Task Contracts Must Pin

Populate `planningContext.sharedContracts` and per-task `contracts` with concrete facts:

- **Branch & Toolchain:** Enterprise JVM vs. Android (or explicit split in monorepos),
  wrapper (`./gradlew` vs. `./mvnw`), Kotlin version floor, JDK toolchain, AGP major
  track (9.0+ built-in Kotlin vs. 8.x), formatter preset, and detekt track (1.23.x vs. 2.0).
- **Architecture & Package Boundaries:** Base package, module graph (`:feature:*` /
  `:core:*` or backend capabilities), persistence stack (Exposed 1.x `v1.*` vs. Hibernate 7
  vs. Room + DataStore), DI choice (manual/Spring vs. Hilt/Metro/Koin), and navigation
  choice (Navigation 3 vs. 2).
- **API, Wire, & Schema Contracts:** `@Serializable` DTO schemas, RFC 9457 error shapes,
  Flyway/Room migration rules, `explicitApi()` / `.api` binary compatibility, and
  `SavedStateHandle` / `NavKey` contracts.
- **Exact Verification Commands & Environment Honesty:** Repo-root wrapper commands per
  evidence layer plus explicit `PARTIAL` reporting rules if Docker or Android GMD/KVM is
  unavailable.
