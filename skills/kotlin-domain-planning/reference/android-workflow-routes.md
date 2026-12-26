# Android Workflow Routes

Concrete vertical slice blueprints for modern Android Kotlin apps and AAR libraries
defaulting to **AGP 9.0+ built-in Kotlin, Gradle 9.1+, KSP2, Jetpack Compose (Strong
Skipping), Navigation 3, *Now in Android* modularization, Hilt + KSP2, Room/DataStore/
WorkManager, R8 Full Mode + Baseline Profiles, and JUnit 5/AssertK/Turbine**, with
brownfield parity for AGP 8.x, Navigation 2, XML Views, Metro, Koin, and Kotest 6. Every
slice assigns **`android-kotlin-writer`** plus strictly **1–2 passive documentation guides**.

## 1. Setting Up A New AGP 9.0+ Android App (Greenfield)

1. **Slice 1 — Gradle 9.1+ / AGP 9.0+ Scaffold, `build-logic`, And Quality Gates:**
   - **Owner + Guides:** `android-kotlin-writer` + `kotlin-tooling-guide`,
     `kotlin-android-architecture-guide`
   - **Scope:** Initialize `./gradlew` (Gradle 9.1+), `libs.versions.toml`, `build-logic`
     convention plugins, AGP 9.0+ built-in Kotlin (NO `org.jetbrains.kotlin.android`),
     KSP2, `org.jetbrains.kotlin.plugin.compose`, `ktlint`/`ktfmt`, `detekt`, Android Lint,
     R8 Full Mode release config, initial `:app` + `:core:designsystem` / `:core:data`
     seams, and a passing JVM unit test.
   - **Verification:** `./gradlew ktlintCheck detekt lintDebug testDebugUnitTest` exits 0.
2. **Slice 2 — Initial Compose Shell, Navigation 3 Stack, And DI Root:**
   - **Owner + Guides:** `android-kotlin-writer` + `kotlin-android-architecture-guide`,
     `kotlin-style-guide`
   - **Scope:** `@HiltAndroidApp`, main `Activity`, `rememberNavBackStack` + `NavDisplay`
     + `entryProvider`, Material 3 theme, and first stateless screen + `@Preview`.

## 2. Building A Compose Feature Screen + Navigation 3

1. **Slice 1 — Domain/Data Contract And `ViewModel` UDF State:**
   - **Owner + Guides:** `android-kotlin-writer` + `kotlin-android-architecture-guide`,
     `kotlin-style-guide`
   - **Scope:** Feature `UiState` sealed/immutable model, `@HiltViewModel` with
     `StateFlow` (`SharingStarted.WhileSubscribed(5_000)`), `SavedStateHandle` keys, and
     JVM `ViewModel` + `Turbine` + `MainDispatcherRule` unit tests.
2. **Slice 2 — Stateless Compose UI, Route, Navigation 3 Entry, And UI/Screenshot Tests:**
   - **Owner + Guides:** `android-kotlin-writer` + `kotlin-android-architecture-guide`,
     `kotlin-style-guide` (use `kotlin-testing-guide` + `kotlin-style-guide` when adding
     dedicated screenshot or Robolectric/Compose semantics suites)
   - **Scope:** `FeatureRoute` (`collectAsStateWithLifecycle()`) + stateless `FeatureScreen`
     (`modifier: Modifier = Modifier`), `@Serializable NavKey` registration (and
     `ListDetailSceneStrategy` where adaptive), accessibility semantics, and `@Preview`s.

## 3. Building An Offline-First Room, DataStore, And WorkManager Data Layer

1. **Slice 1 — Local Storage Schema, DAOs, And Migrations:**
   - **Owner + Guides:** `android-kotlin-writer` + `kotlin-android-architecture-guide`,
     `kotlin-tooling-guide` (when configuring Room KSP2 / schema export directory)
   - **Scope:** Room `@Entity`/`@Dao` (`Flow` queries), exported JSON schemas, tested
     migrations (no destructive fallback in production), DataStore preferences/proto, and
     DI bindings (`@Binds` / `@Provides`).
2. **Slice 2 — Remote Networking, SSOT Repository, And Sync Worker:**
   - **Owner + Guides:** `android-kotlin-writer` + `kotlin-android-architecture-guide`,
     `kotlin-style-guide`
   - **Scope:** `kotlinx.serialization` network DTOs, Retrofit/OkHttp or Ktor Client with
     auth refresh, SSOT `Repository` writing into Room transactions, `CoroutineWorker` /
     `@HiltWorker` with `NetworkType.CONNECTED` constraints + `enqueueUniqueWork`, and
     JVM repository/worker tests.

## 4. Android Bugfix Or Local Refactor

- **Single cohesive slice:** `android-kotlin-writer` + `kotlin-style-guide` (add
  `kotlin-android-architecture-guide` if changing navigation keys, Room migrations, DI
  scopes, or lifecycle/process-death boundaries). Add a failing JVM/Robolectric/Compose
  regression test first.

## 5. Architecting Or Expanding An Android Test Suite

1. **Slice 1 — Test Harness, Screenshot Plugin, And GMD Configuration:**
   - **Owner + Guides:** `android-kotlin-writer` + `kotlin-testing-guide`,
     `kotlin-tooling-guide`
   - **Scope:** Wire Robolectric (`isIncludeAndroidResources = true`), Compose Preview
     Screenshot Testing (`com.android.compose.screenshot` on AGP 9.0–9.4 or native AGP
     9.5+ test suites; or Roborazzi/Paparazzi), Gradle Managed Devices, Kover aggregation,
     and `:core:testing` fakes.
2. **Slice 2 — Unit, Compose Semantics, Screenshot, And GMD Test Authoring:**
   - **Owner + Guides:** `android-kotlin-writer` + `kotlin-testing-guide`,
     `kotlin-style-guide`
   - **Scope:** `ViewModel` + Turbine tests, Room `MigrationTestHelper`, Compose semantics
     + accessibility checks, `@PreviewTest` golden suites, and GMD/Macrobenchmark journeys.

## 6. AGP 9.0 / KSP2 Upgrades, R8 Optimization, Baseline Profiles, And AAR Releases

1. **Slice 1 — AGP 9.0+ / KSP2 Build Modernization (when migrating from AGP 8.x):**
   - **Owner + Guides:** `android-kotlin-writer` + `kotlin-tooling-guide`
   - **Scope:** Upgrade Gradle 9.1+ and AGP 9.0+, remove `org.jetbrains.kotlin.android`
     in favor of built-in Kotlin, replace KAPT with KSP2, migrate legacy variant DSL to
     `androidComponents`, and verify `lintDebug testDebugUnitTest assembleRelease`.
2. **Slice 2 — R8 Full Mode, Baseline Profiles, Or AAR Publishing:**
   - **Owner + Guides:** `android-kotlin-writer` + `kotlin-tooling-guide`,
     `kotlin-android-architecture-guide` (drop the architecture guide for pure AAR
     publishing/signing slices)
   - **Scope:** Surgical R8/consumer keep rules, `:benchmarks` Baseline Profile generation
     + Macrobenchmark verification, `explicitApi()` + `checkKotlinAbi` for AARs, and local
     `assembleRelease`/`publishToMavenLocal` checks (explicit authorization required before
     Play Store or Maven Central release).
