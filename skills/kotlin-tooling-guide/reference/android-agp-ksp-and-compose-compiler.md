# Android AGP, KSP, And Compose Compiler

Android Gradle Plugin (AGP) 9.0+ fundamentally changed how Kotlin integrates with Android
modules. Detect the repository's AGP major version first and apply the exact matching
plugin wiring.

## AGP 9.0+ Built-In Kotlin (Greenfield Default)

AGP 9.0+ enables **built-in Kotlin support by default** in standard Android application
and library modules (`com.android.application`, `com.android.library`):

- **Do NOT apply `org.jetbrains.kotlin.android` (`kotlin-android`)** on AGP 9.0+ standard
  Android modules — AGP registers Kotlin compilation automatically and applying the
  legacy plugin causes configuration conflicts or redundant wiring.
- **Compatibility floors:** AGP 9.0+ requires **Gradle 9.1+**, **KGP 2.2.10+** (bundled
  runtime floor; Android modules may trail the latest standalone Enterprise JVM Kotlin
  minor release), **JDK 17+** for the Gradle daemon, and defaults to modern SDK Build
  Tools (`36.0.0+`, API `36.1+`).
- **Configure Kotlin options via the `kotlin { compilerOptions { ... } }` extension**
  rather than deprecated `android.kotlinOptions { ... }`.
- **New AGP Variant API only:** AGP 9.0 removes legacy `android.applicationVariants` /
  `libraryVariants` DSL implementations; use `androidComponents { onVariants { ... } }`
  for all variant customization.
- **Brownfield AGP 8.x parity:** In existing AGP 8.x repositories, preserve
  `org.jetbrains.kotlin.android` unless an explicit AGP 9.0 migration is requested.
- **KMP caveat:** Kotlin Multiplatform modules do not use AGP built-in Kotlin and are
  outside this skill's scope.

## KSP2 Replacing KAPT

- **Default to KSP2 (`com.google.devtools.ksp`)** for all Kotlin annotation processors
  (Room, Hilt, Moshi/serialization codegen, custom processors). KSP2 runs directly on the
  modern Kotlin analysis stack without generating Java stubs and delivers major build
  speedups over KAPT.
- **Avoid KAPT in greenfield modules:** KAPT slows incremental builds and requires
  stub-generation overhead. Preserve KAPT only in brownfield modules whose processor
  lacks a KSP2 artifact, and isolate it to the narrowest possible module.
- **Keep KSP version aligned** with the repository's KGP version in `libs.versions.toml`.

## Compose Compiler Gradle Plugin And Stability

- Apply **`org.jetbrains.kotlin.plugin.compose`** (distributed in lockstep with Kotlin
  2.0+) and enable `android { buildFeatures { compose = true } }` on UI modules.
- **Strong Skipping Mode** is enabled by default since Kotlin 2.0.20 — do not add obsolete
  `composeCompiler` flags merely to turn it on.
- **Stability configuration and metrics:**
  - Declare external immutable types (such as `java.time.*`, `kotlinx.collections.immutable.*`,
    or domain models from non-Compose modules) in a checked-in
    `compose_compiler_config.conf` wired via
    `composeCompiler { stabilityConfigurationFiles.add(...) }`.
  - Generate compiler metrics/reports on demand (`metricsDestination`, `reportsDestination`)
    only when diagnosing recomposition hotspots — keep metrics disabled during routine
    builds to preserve build cacheability.

## Build Types And Product Flavors

- Keep `buildTypes` (`debug`, `release`, plus optional `benchmark` with
  `matchingFallbacks += listOf("release")`) concise and predictable.
- Use `applicationIdSuffix = ".debug"` on `debug` builds so debug and release builds can
  coexist on test devices.
- Avoid exploding flavor dimensions unnecessarily; prefer runtime config or feature flags
  over 10+ variant combinations that multiply build and CI matrix time.
