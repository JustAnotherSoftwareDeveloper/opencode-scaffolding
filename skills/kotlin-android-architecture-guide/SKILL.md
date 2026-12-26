---
name: kotlin-android-architecture-guide
description: "Use as passive guidance for Android Kotlin system architecture: Now in Android modularization, Jetpack Compose UDF/ViewModel/StateFlow, Navigation 3 adaptive layouts, Hilt/Metro/Koin DI, offline-first Room and DataStore, networking, WorkManager and lifecycle, security/privacy, and Baseline Profiles."
selection:
  role: reference
  tags:
    actions: [architect Android app, design Compose UI state, design Navigation 3, configure Android DI, design Room offline-first, optimize Android performance]
    inputs: [Android architecture requirements, Compose screen design, Android data or DI requirements]
    outputs: [Android Kotlin architecture guidance]
    topics: [Android architecture, Now in Android, Jetpack Compose, UDF, Navigation 3, Hilt, Metro, Koin, Room, DataStore, WorkManager, Baseline Profiles]
    environments: [Android Kotlin app, Android AAR library]
    constraints: [passive reference, Android Kotlin scope, preserve existing brownfield architecture unless migrating]
  use_when:
    - "designing Android modules, Compose UDF, Navigation 3, Hilt/Metro/Koin DI, Room/DataStore, WorkManager, or Baseline Profiles"
  not_for:
    - "Enterprise JVM server, Ktor, Spring Boot, or Clikt CLI architecture (use kotlin-enterprise-architecture-guide)"
    - "code-level Kotlin idioms, coroutines, or Compose naming/Modifier style (use kotlin-style-guide)"
    - "AGP 9.0, KSP2, R8, Android Lint, signing, or AAR publishing build setup (use kotlin-tooling-guide)"
    - "Robolectric, Compose UI tests, screenshot tests, GMD, or Macrobenchmark suites (use kotlin-testing-guide)"
    - "Kotlin Multiplatform iOS/JS/Wasm targets or legacy Java-only Android development"
  supports: [android-kotlin-writer]
class: documentation
---

# Android Kotlin Architecture Guide

Passive architectural reference for designing modern, offline-first **Android Kotlin**
applications and AAR libraries — defaulting to ***Now in Android* layered modularization**,
**Jetpack Compose (Strong Skipping)**, **Navigation 3**, **Hilt + KSP2**, **Room +
DataStore + WorkManager**, and **Baseline Profiles** on greenfield projects, with
first-class parity for **Metro DI**, **Koin**, **Navigation 2**, and **XML Views** in
brownfield repositories.

Preserve an existing repository's module structure, DI framework, navigation library, and
UI toolkit unless migration is explicitly requested. For code-level Compose and Kotlin
style, load `kotlin-style-guide` and consult
`kotlin-style-guide -> reference/compose-and-android-style.md`; for AGP 9.0+, KSP2, and
Compose Compiler wiring, load `kotlin-tooling-guide` and see
`kotlin-tooling-guide -> reference/android-agp-ksp-and-compose-compiler.md`, and for
Android Lint, R8 Full Mode, and Baseline Profile plugins, see
`kotlin-tooling-guide -> reference/android-lint-r8-and-shrinking.md`.

## Reference Files

- [Modularization And Layers](reference/modularization-and-layers.md) — *Now in Android*
  module topology (`:app`, `:feature:*`, `:core:ui`, `:core:designsystem`, `:core:domain`,
  `:core:data`, `:core:database`, `:core:network`), strict inward dependency rules, and
  single-module graduation path.
- [Compose UI And UDF](reference/compose-ui-and-udf.md) — Unidirectional Data Flow,
  `ViewModel` + immutable `StateFlow` + `collectAsStateWithLifecycle()`, one-off events
  as state, Strong Skipping stability, and side-effect APIs.
- [Navigation And Adaptive Layouts](reference/navigation-and-adaptive-layouts.md) —
  **Jetpack Navigation 3** (`SnapshotStateList<NavKey>`, `rememberNavBackStack`,
  `NavDisplay`, `entryProvider`, `ListDetailSceneStrategy`), deep links, and brownfield
  Navigation 2 / XML Views parity.
- [Dependency Injection](reference/dependency-injection.md) — **Hilt + KSP2** greenfield
  default (`@HiltAndroidApp`, `@HiltViewModel`, scoped modules), **Metro** FIR/IR
  compiler-plugin DI parity, and **Koin** / Dagger-Anvil brownfield parity.
- [Local Storage And Offline-First](reference/local-storage-and-offline-first.md) —
  Single Source of Truth repositories, **Room + KSP2** schema export and migrations,
  reactive `Flow` DAO queries, and **DataStore** (Preferences/Proto) replacing
  `SharedPreferences`.
- [Networking And Serialization](reference/networking-and-serialization.md) — Ktor
  Client vs. Retrofit + OkHttp, `kotlinx.serialization`, token refresh interceptors,
  offline sync error modeling, and network-to-domain DTO isolation.
- [Background Work And Lifecycle](reference/background-work-and-lifecycle.md) —
  **WorkManager** + `CoroutineWorker`, process-death survival (`SavedStateHandle`),
  configuration changes, foreground services, and Doze/battery constraints.
- [Security, Privacy, And Permissions](reference/security-privacy-and-permissions.md) —
  Android Keystore, runtime permission flows, scoped storage, App Links / deep link
  validation, network security config, and zero hardcoded secrets.
- [Performance And Baseline Profiles](reference/performance-and-baseline-profiles.md) —
  Cold startup optimization, Compose recomposition profiling, **Baseline Profiles**,
  `LazyColumn` keys/contentType discipline, and leak prevention.
