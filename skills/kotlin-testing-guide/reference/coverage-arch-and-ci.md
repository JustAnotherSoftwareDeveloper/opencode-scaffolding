# Coverage, Architecture, And CI

Measure Kotlin coverage with Kotlin-aware bytecode instrumentation and enforce module
architecture automatically on every pull request.

## Kotlin-Native Coverage With JetBrains Kover

- **Default to `org.jetbrains.kotlinx.kover`** for Kotlin JVM and Android repositories.
  Unlike JaCoCo, Kover natively understands Kotlin inline functions, suspend state
  machines, default-parameter synthetic methods, and `@JvmInline value class` bytecode.
- **Aggregate multi-module coverage** in the root (or dedicated `:coverage`) Gradle
  module using `dependencies { kover(projects.orders); kover(projects.feature.checkout) }`
  so `./gradlew koverHtmlReport koverXmlReport koverVerify` evaluates the whole project.
- **Clean denominator hygiene:** Exclude generated code (`*_*Factory`, `*_Impl`,
  `BuildConfig`, `R`, `ComposableSingletons*`, Room/Hilt generated packages) inside
  `kover { reports { filters { excludes { ... } } } }` — never exclude hand-written
  business packages just to inflate percentages.
- **Require meaningful branch/line floors** on domain and data layers rather than chasing
  100% coverage on thin DI wiring or UI preview functions.
- Preserve JaCoCo only in brownfield mixed Java+Kotlin repos where JaCoCo reporting is
  already standardized across the organization.

## Architecture Fitness Tests (Konsist / ArchUnit)

- **Konsist (Kotlin-native default):** Runs as fast JUnit tests parsing Kotlin source
  directly — ideal for enforcing Kotlin-specific rules (no `GlobalScope`, no `data class`
  with `@Entity`, `ViewModel` classes inherit `ViewModel` and expose only `StateFlow`,
  `:feature:*` modules never import sibling `:feature:*` packages, public APIs in
  `:core:domain` have zero Android imports).
- **ArchUnit parity:** Preferred in mixed Java+Kotlin Enterprise repos already running
  ArchUnit rules across JVM bytecode.

## CI Execution Tiers

Split CI verification into fast merge-blocking gates and heavier integration/device jobs
(load `kotlin-tooling-guide` and consult
`kotlin-tooling-guide -> reference/dependency-governance-and-ci.md` for full CI pipeline
wiring):

- **Fast PR gate:** Formatting + static analysis (`spotlessCheck`/`ktlintCheck`,
  `detekt`, Android `lintDebug`), JVM unit tests (`test` / `testDebugUnitTest`), ABI
  checks (`checkKotlinAbi`), architecture tests, and `koverVerify`.
- **Integration / UI gate:** Enterprise Testcontainers (`integrationTest`), Android
  screenshot validation (`validateDebugScreenshotTest`), and GMD instrumented tests on
  Linux KVM runners or nightly/release branches when emulator minutes are constrained.
