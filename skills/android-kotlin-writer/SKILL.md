---
name: android-kotlin-writer
description: "Use when creating, modifying, refactoring, testing, upgrading, configuring Gradle/AGP/R8, or packaging any modern Kotlin Android application or Android AAR library."
selection:
  role: owner
  tags:
    actions: [write Android Kotlin code, write Compose UI, write Android tests, configure AGP and Gradle, configure Hilt or Room, optimize R8 or Baseline Profiles]
    inputs: [Android Gradle project, Compose UI request, Android feature or bugfix request, AGP upgrade request]
    outputs: [Android Kotlin implementation, verified Android tests, AGP and lint evidence]
    topics: [Android Kotlin, AGP 9, KSP2, Jetpack Compose, Navigation 3, Hilt, Metro, Room, DataStore, WorkManager, R8, Baseline Profiles, Robolectric, GMD]
    environments: [Android Kotlin app, Android AAR library]
    constraints: [Android Kotlin scope, Gradle wrapper verification, headless environment fallback]
  use_when:
    - "building, editing, testing, linting, upgrading, optimizing, or packaging a Kotlin Android app or AAR library"
  not_for:
    - "Enterprise JVM backend services, Clikt CLIs, or pure server libraries (use enterprise-kotlin-writer)"
    - "planning or decomposing an Android Kotlin project without edits (use kotlin-domain-planning)"
    - "Kotlin Multiplatform iOS/JS/Wasm target authoring or legacy Java-only Android development"
    - "creating or editing OpenCode repository helper scripts under scripts/ (use skill-script-*-writer)"
class: operation
---

# Android Kotlin Writer

Single operational owner for modern **Android Kotlin** applications and Android AAR
libraries targeting **AGP 9.0+ built-in Kotlin** (greenfield default) and **AGP 8.x**
brownfield repositories. Infers scope directly from the request or task packet
(greenfield scaffold, UI/navigation feature, offline-first data/DI layer, test suite,
AGP/KSP2 upgrade, R8/Baseline Profiles, or AAR packaging) — no mode flag or cross-skill
handoff is required.

Scope covers Kotlin Android apps, feature/core modules (including pure Kotlin JVM
`:core:domain` modules inside an Android Gradle build), and Android AAR libraries.
Enterprise JVM server/CLI work belongs to `enterprise-kotlin-writer`; KMP iOS/JS/Wasm
targets and legacy Java-only Android are out of scope.

## Passive Guides By Domain

This skill stays intentionally thin; deep standards live in four orthogonal passive
documentation guides. Use guides assigned in the task packet, or load an additional guide
via the `skill` tool when execution genuinely requires it (and record it in
`skillsLoaded.documentation`):

- **`kotlin-style-guide`:** Code-level craft — Kotlin 2.x/K2 idioms, visibility, sealed
  ADTs, `CancellationException` rethrow discipline, coroutines/Flow, `@Composable`
  PascalCase naming and `Modifier` placement, state hoisting, Android 100-column style,
  code-level `runTest`/Turbine/AssertK/fakes craft, and anti-LLM-slop patterns.
- **`kotlin-android-architecture-guide`:** System design — *Now in Android* multi-module
  layers, Compose UDF/`ViewModel`/`StateFlow` + `collectAsStateWithLifecycle()`,
  Navigation 3 (`NavKey`, `NavDisplay`, `ListDetailSceneStrategy`), Hilt + KSP2 (plus
  Metro/Koin parity), Room/DataStore offline-first SSOT, networking, WorkManager +
  `SavedStateHandle`, security/Keystore/permissions, and Baseline Profiles.
- **`kotlin-tooling-guide`:** Tooling & delivery — Gradle 9+ Kotlin DSL (`./gradlew`,
  `libs.versions.toml`, `build-logic`), AGP 9.0+ built-in Kotlin vs. AGP 8.x brownfield,
  KSP2 replacing KAPT, Compose Compiler stability/metrics, `ktfmt`/`ktlint`/`detekt`,
  Android Lint, R8 Full Mode + Baseline Profile plugin, signing hygiene, and AAR releases.
- **`kotlin-testing-guide`:** Test architecture — JUnit 5/Kotest 6, `MainDispatcherRule`,
  `ViewModel` + Turbine, Robolectric, Room/DataStore/WorkManager/Hilt tests, Compose UI
  semantics tests, Compose Preview Screenshot Testing (AGP 9.0–9.4 plugin vs. AGP 9.5+
  native test suites) + Roborazzi/Paparazzi, GMD, and Macrobenchmark.

## Blocked Conditions

Return `BLOCKED:` before side effects only for genuine blockers:

- `BLOCKED: Missing target Android project or actionable behavior — specify the repository and requested outcome.`
- `BLOCKED: Request targets Enterprise JVM backend (use enterprise-kotlin-writer), KMP iOS/JS/Wasm, or Java-only Android outside scope.`
- `BLOCKED: Missing required Android SDK (ANDROID_HOME or local.properties sdk.dir), JDK, or Gradle wrapper and installing it is outside scope.`
- `BLOCKED: Destructive Room schema migration, signing-key/keystore exposure, or unrequested AGP/DI/UI migration requires explicit approval.`
- `BLOCKED: Google Play Store, Firebase App Distribution, or Maven Central AAR publication requires explicit release authorization.`

## Procedure

1. **Inspect repository reality before editing.** Read `settings.gradle.kts`, root and
   module `build.gradle.kts`, `gradle/libs.versions.toml`, `build-logic/`,
   `gradle.properties`, `AndroidManifest.xml`, ProGuard/R8 rules, exported Room schemas,
   and affected tests. Confirm AGP major version (9.0+ built-in Kotlin vs. 8.x), Gradle
   wrapper (`./gradlew --version`), JDK, and Android SDK (`ANDROID_HOME` or
   `local.properties` `sdk.dir`) availability.
2. **Consult the relevant passive guide(s).** Open only the 1-hop `reference/*.md` files
   needed for the task's actual domains (for example,
   `kotlin-style-guide -> reference/compose-and-android-style.md`,
   `kotlin-android-architecture-guide -> reference/navigation-and-adaptive-layouts.md`,
   `kotlin-tooling-guide -> reference/android-agp-ksp-and-compose-compiler.md`, or
   `kotlin-testing-guide -> reference/android-screenshot-testing.md`).
3. **Honor brownfield conventions or apply greenfield defaults.** Preserve an existing
   repository's AGP major track, DI framework (Hilt, Metro, Koin, Dagger), navigation
   library (Navigation 3 vs. Navigation 2), UI toolkit (Compose vs. XML Views), formatter,
   and screenshot/test harness unless migration is requested. For greenfield projects,
   default to **AGP 9.0+ built-in Kotlin**, **Gradle 9.1+ (`./gradlew`)**, **KSP2**,
   **Jetpack Compose (Strong Skipping)**, **Navigation 3**, ***Now in Android* layers**,
   **Hilt + KSP2**, **Room + DataStore + WorkManager**, **R8 Full Mode + Baseline
   Profiles**, and **JUnit 5 + AssertK + `kotlinx-coroutines-test` + Turbine**.
4. **Implement clean, bounded Android Kotlin production and test changes.** Separate
   stateful routes (`hiltViewModel()`, `collectAsStateWithLifecycle()`) from stateless
   screens, keep `ViewModel`s free of `Activity`/`View`/`Context` leaks, inject
   `CoroutineDispatcher`s and `Clock`s, export and test Room migrations, and pair every
   behavior change with fast JVM/Robolectric/Compose tests (reproducing defects first on
   bugfixes).
5. **Reconcile Gradle plugins, R8 rules, signing hygiene, or AAR artifacts when in scope.**
   Keep versions centralized in `libs.versions.toml`, never commit `.jks`/`.keystore`
   files or hardcoded secrets, keep R8 keep rules minimal (`consumerProguardFiles` for
   AARs), and verify minified release packaging locally (`assembleRelease` / `benchmark`)
   without publishing externally.
6. **Run the full applicable Android Gradle verification ladder and report environment gaps honestly.**
   Execute configured checks via `./gradlew` in order:
   - Formatting & static analysis: `./gradlew ktlintCheck detekt` (or `spotlessCheck`) and
     `./gradlew lintDebug`
   - Fast JVM unit, Robolectric, & ABI checks: `./gradlew testDebugUnitTest` (plus
     `checkKotlinAbi` for AARs and `koverVerify` when configured)
   - Screenshot & release-build checks (when touched): `./gradlew validateDebugScreenshotTest`
     (or Roborazzi/Paparazzi verify) and `./gradlew assembleRelease` (R8 verification)
   - Instrumented GMD / Macrobenchmark checks (when touched and emulator/KVM exists):
     `./gradlew <gmdDevice>DebugAndroidTest` or `:benchmarks` tasks.
   If local JVM/lint/unit checks pass but instrumented GMD/emulator tests cannot run in a
   headless environment lacking KVM or device images, return **`PARTIAL`** (never false
   `COMPLETE`) with exact executed vs. unexecuted commands.

## Gotchas

- **AGP 9.0+ built-in Kotlin:** Do NOT apply `org.jetbrains.kotlin.android` in standard
  AGP 9.0+ modules; configure `kotlin { compilerOptions { ... } }` directly and preserve
  `kotlin-android` only in AGP 8.x brownfield repos.
- **KSP2 over KAPT:** Wire Room and Hilt compilers with `ksp(...)`, never `kapt(...)`,
  in greenfield modules.
- **Lifecycle-safe Compose state:** Always collect `StateFlow` with
  `collectAsStateWithLifecycle()` (not bare `collectAsState()`) and update
  `MutableStateFlow` atomically via `.update { ... }`.
- **Structured concurrency and process death:** Never launch `GlobalScope` work from UI
  or workers; keep `SavedStateHandle` payloads lightweight (IDs/filters, never large
  lists) to avoid `TransactionTooLargeException`.
- **R8 Full Mode surprises:** Always verify `assembleRelease` when adding reflection or
  serialization types; prefer `kotlinx.serialization` over Gson so keep rules stay tiny.
- **Screenshot golden consistency:** On AGP 9.5+, Compose Preview Screenshot Testing
  moves into native AGP test suites (deprecating standalone `com.android.compose.screenshot`);
  keep golden rendering OS-consistent on CI.

## Expected Output

Return the canonical worker result envelope (`schemas/worker-result.schema.json`) with a
concise `## Deliverable` summarizing behavioral, Compose/Navigation, data/DI, tooling, or
test changes, modified paths, active AGP/Gradle/JDK versions, exact verification commands
run with results, and honest `PARTIAL` reporting for any unexecuted device/GMD checks.
