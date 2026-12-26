# Formatting And Static Analysis

Let automated formatters and static analyzers enforce mechanical style so code reviews
focus on semantics, concurrency, and architecture. Preserve the repository's existing
formatter (`ktfmt`, `ktlint`, or Spotless) and rule set unless migration is requested.

## Formatter Selection: `ktfmt` vs. `ktlint`

Choose one authoritative formatter per repository — never run competing formatters on the
same Kotlin files.

- **`ktfmt` (opinionated deterministic reformatting, ideal via Spotless):**
  - `--kotlinlang-style` (4-space indentation): aligns with JetBrains Kotlin Coding
    Conventions and the open-source Android Kotlin Style Guide. Preferred default when
    using `ktfmt` in standard Enterprise JVM and open-source Android repos.
  - `--google-style` (2-space indentation): Google internal style; preserve only in repos
    that explicitly standardize on 2-space `ktfmt`.
  - Pair with `com.diffplug.spotless` (`spotless { kotlin { ktfmt().kotlinlangStyle() } }`)
    for fast incremental checks (`./gradlew spotlessCheck`) and auto-formatting
    (`./gradlew spotlessApply`), with `ratchetFrom("origin/main")` in brownfield repos.
- **`ktlint` 1.x (`.editorconfig`-driven linter and formatter):**
  - Set `ktlint_code_style = ktlint_official` (default) for Enterprise JVM Kotlin or
    `ktlint_code_style = android_studio` for Android repos following Android Studio's
    100-column layout.
  - Enable Compose-aware rules (`io.nlopez.compose.rules:ktlint`) in Android Compose
    projects so `@Composable` naming, `Modifier` defaults, and parameter ordering are
    checked automatically.
  - Disable overlapping formatting rules in `detekt` when `ktlint` or `ktfmt` already
    owns formatting.

## Static Analysis With `detekt`

`detekt` currently operates on two distinct plugin tracks — match the repository's track
deliberately:

- **Production-stable 1.x track (`io.gitlab.arturbosch.detekt`, `1.23.x`):**
  - Default for production repositories requiring stable plugin and custom-rule
    compatibility.
  - Keep a checked-in `config/detekt/detekt.yml` with `buildUponDefaultConfig = true`
    and enable type-resolution tasks (`detektMain`, `detektTest`, or Android variant tasks)
    for rules requiring type info (such as unused private members or unsafe casts).
  - Add `io.nlopez.compose.rules:detekt` in Android Compose repositories.
- **Next-generation 2.0 pre-release track (`dev.detekt`, `2.0` alpha/pre-release):**
  - Rewritten directly on the official Kotlin Analysis API (dropping the legacy K1
    frontend) with updated Ktlint integration and support for modern Kotlin 2.5+ / Gradle 9
    / AGP 9 toolchains.
  - Requires **Java 17+**, **Gradle 8.14+**, and **AGP 8.8.2+** minimums.
  - Introduces breaking migration changes: all plugin IDs, packages, and Maven
    coordinates move from `io.gitlab.arturbosch.detekt` to `dev.detekt`, baseline file
    separators change from `$` to `:` (1.x baselines must be regenerated), and standard
    rules group under the `standard-library` rule set.
  - Adopt `dev.detekt` 2.0 only when the repository explicitly opts into the 2.0
    pre-release track or once 2.0 reaches stable GA; do not silently swap plugin IDs in a
    stable 1.x repo.

## Architecture Fitness With Konsist

- Use **Konsist** (Kotlin-native AST rules) or **ArchUnit** (JVM bytecode rules, often
  preferred in mixed Java+Kotlin Enterprise repos) to enforce layer boundaries,
  `internal` implementation isolation, and naming invariants as fast JUnit tests.
- Keep architecture checks deterministic and fast so they run inside `./gradlew check`
  rather than as manual periodic audits.
