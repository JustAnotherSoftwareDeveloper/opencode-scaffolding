# Modularization And Layers

Follow Google's ***Now in Android*** layered architecture so feature teams iterate
independently, incremental Gradle builds stay fast, and business logic stays decoupled
from Android framework types.

## Reference Multi-Module Topology

- **`:app`:** Thin composition shell — `Application` class, main `Activity`, top-level
  Navigation 3 `NavDisplay` / `entryProvider` wiring, and DI graph root. Keep feature
  business logic and screens out of `:app`.
- **`:feature:<name>`:** Self-contained vertical feature modules (route composables,
  screens, `ViewModel`, feature-local UI models, and Navigation 3 `NavKey` entry
  registrations). **Feature modules never depend on each other directly** — navigate via
  shared route keys or top-level navigation callbacks.
- **`:core:designsystem` & `:core:ui`:** Reusable Compose theme tokens, base components,
  and shared UI chrome (`:core:designsystem` has zero domain/data dependencies).
- **`:core:model` & `:core:domain`:** Pure Kotlin JVM modules (`kotlin("jvm")` — no
  Android SDK dependency!) containing immutable domain models and optional reusable use
  cases that combine multiple repositories. Omit thin pass-through use cases that only
  delegate to a single repository method.
- **`:core:data`:** Offline-first `Repository` implementations coordinating local storage
  and remote sources, exposing `Flow<DomainModel>` outward.
- **`:core:database` & `:core:network`:** Encapsulated Room database/DAOs and
  Retrofit/Ktor API clients, keeping `@Entity` and `@Serializable` network DTOs `internal`
  or strictly mapped before leaving `:core:data`.

## Single-Module Graduation Path

- Small apps or early prototypes can start in one `:app` module using strict package
  boundaries (`feature/<name>`, `core/data`, `core/domain`, `core/ui`), then extract
  Gradle modules along those exact package seams once build times or team size justify it.
- Keep build wiring DRY using `build-logic` convention plugins (see
  `kotlin-tooling-guide -> reference/gradle-and-workspaces.md`).
- Enforce dependency direction automatically in CI with Konsist or module-graph assertions
  (for example, banning `:feature:*` → `:feature:*` and `:core:domain` → `android.*`).
