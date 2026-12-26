---
name: kotlin-tooling-guide
description: "Use as passive guidance for Kotlin tooling and delivery across Enterprise JVM and Android: Gradle 9 Kotlin DSL, K2 compiler/ABI safety, ktfmt/ktlint/detekt/Kover, Maven brownfield parity, Maven Central publishing, and AGP 9.0+/KSP2/R8/release tooling."
selection:
  role: reference
  tags:
    actions: [configure Gradle, configure Maven, configure Kotlin static analysis, configure AGP, package Kotlin library, publish to Maven Central]
    inputs: [build.gradle.kts, settings.gradle.kts, libs.versions.toml, pom.xml, dependency request, packaging request]
    outputs: [Kotlin tooling and build configuration guidance]
    topics: [Gradle 9, Kotlin 2.x, K2 compiler, abiValidation, ktfmt, ktlint, detekt, Kover, AGP 9, KSP2, R8, Maven Central Portal]
    environments: [Kotlin JVM service, Kotlin CLI, Kotlin library, Android Kotlin app, Android AAR library]
    constraints: [passive reference, Kotlin-only scope, preserve existing repo build tool unless migrating]
  use_when:
    - "configuring Gradle, Maven, K2 compiler options, ABI checks, ktfmt, ktlint, detekt, Kover, AGP, KSP2, R8, CI, or releases"
  not_for:
    - "code-level Kotlin idioms, coroutines, Compose style, or unit-test craft (use kotlin-style-guide)"
    - "Enterprise JVM service, CLI, or database architecture (use kotlin-enterprise-architecture-guide)"
    - "Android Compose, Navigation 3, DI, Room, or WorkManager architecture (use kotlin-android-architecture-guide)"
    - "test suite architecture, Turbine, Testcontainers, screenshot, or GMD test setup (use kotlin-testing-guide)"
    - "Kotlin Multiplatform iOS/JS/Wasm targets or pure Java builds (use java-tooling-guide for Java)"
  supports: [enterprise-kotlin-writer, android-kotlin-writer]
class: documentation
---

# Kotlin Tooling Guide

Passive reference for modern Kotlin build toolchains, compiler and ABI safety,
formatting and static analysis, dependency governance, packaging, and release pipelines
across **Enterprise JVM Kotlin** and **Android Kotlin**.

Preserve an existing repository's build tool (`./gradlew` vs. `./mvnw`), formatter,
AGP major track, and plugin pipeline unless migration is explicitly requested. For
greenfield work, default to **Gradle 9+ Kotlin DSL (`./gradlew`)**, **`libs.versions.toml`**,
**`build-logic` convention plugins**, **Kotlin 2.5+ (K2)**, and **AGP 9.0+ built-in
Kotlin + KSP2** on Android.

## Shared Tooling References

- [Gradle And Workspaces](reference/gradle-and-workspaces.md) — Gradle 9+ Kotlin DSL
  (`./gradlew`), `libs.versions.toml`, `build-logic` included builds, Configuration
  Cache, JVM Toolchains, and targeted module tasks.
- [Compiler, ABI, And Null Safety](reference/compiler-abi-and-null-safety.md) — K2
  `compilerOptions`, `-Werror`/`allWarningsAsErrors` posture, Explicit API mode, KGP
  `abiValidation` (`./gradlew checkKotlinAbi`), and JSpecify nullability flags.
- [Formatting And Static Analysis](reference/formatting-and-static-analysis.md) —
  `ktfmt` (`--kotlinlang-style` vs. `--google-style`), `ktlint` 1.x (`ktlint_official`
  vs. `android_studio`), `detekt` (`io.gitlab.arturbosch.detekt` 1.23.x stable vs.
  `dev.detekt` 2.0 pre-release), Spotless, and Konsist.
- [Dependency Governance And CI](reference/dependency-governance-and-ci.md) —
  Stdlib/kotlinx-first selection, BOM alignment, `implementation` vs. `api`, Gradle
  dependency verification, Kover coverage gates, and GitHub Actions Gradle caching.

## Enterprise JVM References

- [Enterprise Maven And Plugins](reference/enterprise-maven-and-plugins.md) — Brownfield
  Maven (`./mvnw`) parity, `kotlin-maven-plugin`, `kotlin-spring`, `kotlin-jpa`,
  `all-open`, `no-arg`, and `kotlin-serialization` plugin wiring.
- [Enterprise Packaging And Maven Central](reference/enterprise-packaging-and-maven-central.md) —
  Runnable Ktor/Shadow and Spring Boot layered JARs, GraalVM Native Image, Maven Central
  Portal publishing with `com.vanniktech.maven.publish` (`0.37+`), and clean consumer
  verification.

## Android References

- [Android AGP, KSP, And Compose Compiler](reference/android-agp-ksp-and-compose-compiler.md) —
  AGP 9.0+ built-in Kotlin vs. AGP 8.x `org.jetbrains.kotlin.android`, KSP2 replacing
  KAPT, `org.jetbrains.kotlin.plugin.compose`, stability config/metrics, and variants.
- [Android Lint, R8, And Shrinking](reference/android-lint-r8-and-shrinking.md) —
  Android Lint, Compose lint rules, R8 Full Mode keep rules, resource shrinking, and
  Baseline Profile Gradle plugin wiring.
- [Android Signing, AAR, And Release](reference/android-signing-aar-and-release.md) —
  Release signing hygiene, AAB vs. APK packaging, Android AAR publishing, and release
  authorization boundaries.
