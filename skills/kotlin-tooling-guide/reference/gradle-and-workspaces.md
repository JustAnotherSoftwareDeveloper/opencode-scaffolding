# Gradle And Workspaces

Always invoke the repository's committed wrapper (**`./gradlew`**) — never rely on a
host-installed `gradle` binary whose version can drift from the project's Gradle 9+ and
Kotlin/AGP requirements.

## Greenfield Default: Gradle 9+ Kotlin DSL

- **Kotlin DSL everywhere:** Author `settings.gradle.kts` and `build.gradle.kts` for
  type-safe plugin/dependency accessors, IDE refactoring, and shared Kotlin syntax across
  build and application code.
- **Centralized Version Catalog (`gradle/libs.versions.toml`):** Declare every version,
  library coordinate, bundle, and plugin ID in `libs.versions.toml`. Never hardcode
  version strings inside subproject `build.gradle.kts` files.
- **Explicit JVM Toolchains:** Declare `kotlin { jvmToolchain(21) }` (or `25` for
  Enterprise JVM services; `17`+ floor for Android AGP 9.0+ toolchains) so compilation
  and tests use a reproducible JDK independent of the Gradle daemon runtime.
- **Gradle properties baseline (`gradle.properties`):** Enable Configuration Cache
  (`org.gradle.configuration-cache=true`), parallel execution
  (`org.gradle.parallel=true`), and build caching (`org.gradle.caching=true`) for
  multi-module projects. Set an explicit daemon heap (`org.gradle.jvmargs=-Xmx4g ...`)
  sized to K2 + KSP2 workloads.

## Multi-Module Composition With `build-logic`

- **Prefer `includeBuild("build-logic")` over `buildSrc`:** Editing a single convention
  plugin inside `buildSrc` invalidates every task cache across the entire repository.
  Composite `build-logic` convention plugins scope cache invalidation to the modules that
  apply the changed plugin.
- **Standard convention plugin split:** Keep convention plugins small and composable
  (for example, `myorg.kotlin.jvm.library`, `myorg.kotlin.ktor.service`,
  `myorg.android.application`, `myorg.android.feature`, `myorg.kotlin.detekt`). Register
  each plugin ID inside `build-logic/convention/build.gradle.kts` and access the root
  `libs` catalog via `versionCatalogs.named("libs")`.
- **Type-safe project accessors:** Enable `enableFeaturePreview("TYPESAFE_PROJECT_ACCESSORS")`
  in `settings.gradle.kts` so modules depend on `projects.core.domain` instead of brittle
  string paths (`project(":core:domain")`).

## Configuration Cache Discipline

Gradle 9 treats Configuration Cache as the standard execution mode. Common causes of
cache failures in Kotlin builds:

- Accessing `project.file(...)`, `project.exec(...)`, or `System.getenv(...)` inside task
  execution (`doLast`/`@TaskAction`) instead of injecting `ProviderFactory`,
  `ExecOperations`, or `FileSystemOperations` at configuration time.
- Reading git metadata or files eagerly during configuration without `providers.exec` or
  `providers.fileContents`.
- Calling `tasks.getByName(...)` eagerly instead of lazy `tasks.named(...)` or
  `tasks.configureEach(...)`.

## Targeted Verification Commands

- Run narrow module checks during iteration (`./gradlew :orders:test`,
  `./gradlew :feature:checkout:testDebugUnitTest`) and run the repository verification
  gate (`./gradlew check`) before finishing.
- On CI, pass `--no-daemon --stacktrace` when debugging failures and keep `--offline`
  off unless dependencies are pre-warmed.
