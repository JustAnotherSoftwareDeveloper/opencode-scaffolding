---
name: kotlin-style-guide
description: "Use as passive guidance for Kotlin 2.x/K2 source-code craft across Enterprise JVM and Android: Kotlin and Android/Compose style canon, visibility, data modeling, nullability and context parameters, collections/sequences, errors and CancellationException safety, coroutines/Flow, KDoc, code-level testing craft, JVM/JPA interop, Compose style, and anti-LLM-slop patterns."
selection:
  role: reference
  tags:
    actions: [write Kotlin code, review Kotlin code, refactor Kotlin code]
    inputs: [Kotlin source file, Kotlin unit test, Compose UI file, code review target]
    outputs: [Kotlin source style guidance]
    topics: [Kotlin 2.x, K2 idioms, sealed types, value classes, coroutines, Flow, KDoc, AssertK, Turbine, Compose style, JPA interop, anti-slop]
    environments: [Kotlin JVM service, Kotlin CLI, Kotlin library, Android Kotlin app, Android AAR library]
    constraints: [passive reference, Kotlin-only scope, preserve existing repo conventions]
  use_when:
    - "writing, refactoring, or reviewing Kotlin source files, Compose UI code, or unit tests at the code level"
  not_for:
    - "configuring Gradle, Maven, ktfmt, ktlint, detekt, AGP, KSP2, or releases (use kotlin-tooling-guide)"
    - "Enterprise JVM service, CLI, Exposed/Hibernate, or Docker architecture (use kotlin-enterprise-architecture-guide)"
    - "Android modularization, Navigation 3, DI, Room, or WorkManager architecture (use kotlin-android-architecture-guide)"
    - "test suite architecture, Testcontainers, Robolectric, screenshot, or GMD setup (use kotlin-testing-guide)"
    - "Kotlin Multiplatform iOS/JS/Wasm expect/actual authoring or pure Java code (use java-style-guide for Java)"
  supports: [enterprise-kotlin-writer, android-kotlin-writer]
class: documentation
---

# Kotlin Style Guide

Passive code-level reference for writing idiomatic, null-safe, structured-concurrency
Kotlin source code and unit tests on the **K2 compiler (Kotlin 2.x)** across Enterprise
JVM and Android projects.

## Base Canon And Branch Deltas

Build on three official Kotlin style authorities without repeating basic syntax:

- **JetBrains Kotlin Coding Conventions (Shared Baseline):** 4-space indentation,
  `camelCase` functions and properties, `PascalCase` types, trailing commas at
  declaration sites, expression bodies for concise single-expression functions, and
  preferring immutability (`val`, read-only collections).
- **Android Kotlin Style Guide Delta:** Shares 4-space indentation and declaration-site
  trailing commas, adds a **100-character line limit**, and uses `ktlint`
  `android_studio` style when configured. (Preserve 2-space `ktfmt --google-style` only
  in repositories already standardized on it.)
- **Jetpack Compose API Guidelines Delta:** `@Composable` functions that emit UI use
  `PascalCase` names and return `Unit`; `@Composable` functions that return a value use
  `camelCase`. Accept an optional `modifier: Modifier = Modifier` as the first optional
  parameter on every UI-emitting component.

## Tool-Enforced vs. Prose-Guided Boundary

Delegate formatting, import sorting, unused declarations, and mechanical rule checks to
the automated toolchain documented in
`kotlin-tooling-guide -> reference/formatting-and-static-analysis.md` and
`kotlin-tooling-guide -> reference/compiler-abi-and-null-safety.md` (`ktfmt` or
`ktlint`, `detekt`, Compose lint rules, and K2 strict JSpecify/JSR-305 compiler flags).
This guide focuses on API design, type modeling, coroutine/Flow safety, framework interop
hazards, and subtle bugs that formatters cannot catch.

## Conflict Precedence

When conventions conflict inside an existing repository, resolve in this order:

- **Public binary and wire contracts:** Preserve existing public signatures, ABI dumps
  (`.api`), `@SerialName` JSON fields, and `@JvmName` exports before applying style edits.
- **Repository toolchain configuration:** Follow the project's `.editorconfig`, `ktfmt`/
  `ktlint` preset, `detekt.yml`, and K2 `compilerOptions`.
- **Existing local conventions:** Match surrounding module style unless refactoring is
  explicitly in scope.
- **Kotlin defaults below:** Apply these standards to all new code and greenfield files.

## Shared Reference Files

- [Structure And Visibility](reference/structure-and-visibility.md) — Package-by-feature
  layout, `internal`/`private` defaults, Explicit API discipline, file organization,
  extension placement, and avoiding `object` global mutable state.
- [Data Modeling And Boundaries](reference/data-modeling-and-boundaries.md) — `data class`
  invariants (`-Xconsistent-data-class-copy-visibility`), `sealed interface`/`sealed class`
  ADTs, `@JvmInline value class`, `kotlin.time.Instant`/`Clock` (Kotlin 2.3+), `BigDecimal`
  money, and `kotlinx.serialization` DTO edges.
- [Nullability, Generics, And Types](reference/nullability-generics-and-types.md) — K2
  smart casts, sealing Java platform types (`T!`), eliminating `!!` and `lateinit` abuse,
  declaration-site variance (`in`/`out`), `reified` inline bounds, and context parameters
  (Kotlin 2.4+).
- [Collections, Sequences, And Stdlib](reference/collections-sequences-and-stdlib.md) —
  Read-only vs. immutable contracts, `List` vs. `Sequence` cost model, `buildList`/
  `buildMap`, scope function discipline (`let`/`apply`/`also`/`run`/`with`), `Locale.ROOT`,
  and precompiled `Regex`.
- [Errors And Resource Safety](reference/errors-and-resource-safety.md) — Sealed domain
  outcomes vs. exceptions, `runCatching` `CancellationException` trap, causal chaining,
  `AutoCloseable.use`, `Path`/UTF-8 I/O, and bounded reads.
- [Coroutines And Flow Idioms](reference/coroutines-and-flow-idioms.md) — Structured
  concurrency, `CoroutineDispatcher` injection, `withContext` main-safety, cold `Flow`
  vs. hot `StateFlow`/`SharedFlow`, `flatMapLatest` vs. `collectLatest`, and `NonCancellable`
  cleanup.
- [KDoc And Comments](reference/kdoc-and-comments.md) — Concise KDoc on public APIs
  (`@param`, `@return`, `@throws`, `[Symbol]` links), explaining invariants/why instead of
  restating code, and `TODO(owner/ticket):` hygiene.
- [Testing Best Practices](reference/testing-best-practices.md) — Code-level unit test
  craft: `runTest`/`TestDispatcher`, Cash App `Turbine`, `AssertK`/`kotlin.test`,
  verified handwritten fakes over `MockK` sprawl, and deterministic `Clock` injection.
- [Anti-LLM-Slop Patterns](reference/anti-llm-slop-patterns.md) — Contrastive catalog of
  20 recurring LLM Kotlin/Android failure modes to reject in authoring and review.

## Branch Delta Reference Files

- [JVM Interop And Framework Style](reference/jvm-interop-and-framework-style.md) —
  JSpecify interop, `@JvmStatic`/`@JvmOverloads`/`@JvmName`, JPA `data class` entity ban,
  Hibernate `equals`/`hashCode`, and structured `SLF4J`/`kotlin-logging` idioms.
- [Compose And Android Style](reference/compose-and-android-style.md) — `@Composable`
  naming and `Modifier` placement, state hoisting, `remember`/key stability, avoiding
  `Context` leaks, and Android 100-column style rules.
