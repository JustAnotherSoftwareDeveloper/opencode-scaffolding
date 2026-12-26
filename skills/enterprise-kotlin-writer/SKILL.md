---
name: enterprise-kotlin-writer
description: "Use when creating, modifying, refactoring, testing, upgrading, configuring quality/dependencies, containerizing, or packaging any user Enterprise JVM Kotlin service, CLI, worker, or pure JVM library."
selection:
  role: owner
  tags:
    actions: [write Kotlin JVM code, write Kotlin tests, configure Gradle or Maven, manage Kotlin dependencies, upgrade Kotlin service, package JVM library]
    inputs: [Kotlin JVM project, Gradle or Maven project, feature or bugfix request, Kotlin migration request]
    outputs: [Enterprise JVM Kotlin implementation, verified Kotlin tests, build and quality evidence]
    topics: [Enterprise Kotlin, Kotlin 2.x, Gradle 9, Ktor 3, Exposed 1, Clikt 5, Spring Boot 4, Hibernate 7, Coroutines, Testcontainers, Docker]
    environments: [Kotlin JVM service, Kotlin CLI, Kotlin worker, JVM library]
    constraints: [Enterprise JVM Kotlin scope, bounded authorized changes, verify via wrapper locally, respect existing project conventions]
  use_when:
    - "building, editing, testing, linting, upgrading, containerizing, or packaging a user Enterprise JVM Kotlin project"
  not_for:
    - "Android Kotlin app or AAR library authoring (use android-kotlin-writer)"
    - "planning or decomposing a Kotlin project without edits (use kotlin-domain-planning)"
    - "Kotlin Multiplatform iOS/JS/Wasm target authoring or pure Java projects (use enterprise-java-writer for Java)"
    - "creating or editing OpenCode repository helper scripts under scripts/ (use skill-script-*-writer)"
class: operation
---

# Enterprise Kotlin Writer

Single operational owner for user **Enterprise JVM Kotlin** services, CLIs, background
workers, and pure JVM libraries targeting **Kotlin 2.x (K2)**. Infers scope directly from
the request or task packet (greenfield Gradle scaffold, feature/bugfix + tests, Ktor 3 /
Spring Boot 4 APIs, Exposed 1.x / Hibernate 7 + Flyway persistence, Clikt 5 CLIs,
Java-to-Kotlin or major library upgrades, static analysis/CI setup, Dockerfiles, or Maven
Central packaging) — no mode flag or cross-skill handoff is required.

Scope covers Kotlin JVM services, CLIs, and shared JVM domain/library modules (`.kt`,
`.kts`, Gradle/Maven build files, configs, SQL migrations, and Dockerfiles). Android apps
and AARs belong to `android-kotlin-writer`; KMP iOS/JS/Wasm targets and pure Java apps
are out of scope.

## Passive Guides By Domain

This skill stays intentionally thin; deep standards live in four orthogonal passive
documentation guides. Use the 1–2 guides assigned in the task packet (respecting the
0–2 documentation budget), or load an additional guide selectively via the `skill` tool
only when execution genuinely requires it (and record it in `skillsLoaded.documentation`):

- **`kotlin-style-guide`:** Code-level craft — visibility, `data class`/sealed ADTs/value
  classes, `kotlin.time.Instant`, nullability/platform-type sealing, context parameters,
  `CancellationException` rethrow discipline, coroutines/Flow, JPA `data class` ban,
  code-level `runTest`/Turbine/AssertK/fakes craft, and anti-LLM-slop patterns.
- **`kotlin-enterprise-architecture-guide`:** System design — modular monoliths, Clikt
  5.x CLIs, Ktor 3.x + `kotlinx.serialization` and Spring Boot 4 APIs, Exposed 1.x
  (`org.jetbrains.exposed.v1.*`) + Flyway and Hibernate 7/jOOQ persistence, outbox/Kafka/
  ShedLock workers, Coroutines vs. Virtual Threads, OTel/`MDCContext`, OWASP/Docker, and
  Java-to-Kotlin or major-version migrations.
- **`kotlin-tooling-guide`:** Tooling & delivery — Gradle 9+ Kotlin DSL (`./gradlew`,
  `libs.versions.toml`, `build-logic`), K2 `compilerOptions`/`abiValidation`, `ktfmt`/
  `ktlint`/`detekt` (1.23.x vs. `dev.detekt` 2.0), Kover, brownfield Maven (`./mvnw`) and
  `kotlin-spring`/`kotlin-jpa` plugins, Shadow/Spring JARs, and `com.vanniktech.maven.publish`.
- **`kotlin-testing-guide`:** Test architecture — JUnit 5/Kotest 6, `runTest` + Turbine,
  Kover/Konsist, Ktor `testApplication`, Spring Boot 4 TestContext/`@MockitoBean`/
  `MockMvcTester`, Testcontainers 2.0 + Exposed/Hibernate N+1 checks, WireMock 3, Clikt 5
  tests, PITest, and JMH.

## Blocked Conditions

Return `BLOCKED:` before side effects only for genuine blockers:

- `BLOCKED: Missing target project or actionable behavior — specify the repository and requested outcome.`
- `BLOCKED: Request targets Android (use android-kotlin-writer), KMP iOS/JS/Wasm, or non-Kotlin code outside Enterprise JVM Kotlin scope.`
- `BLOCKED: Missing required JDK or build wrapper (<tool>), or missing Docker daemon when container build/execution is the primary deliverable, and installing it is outside scope (for Testcontainers-only gaps, complete local checks and report PARTIAL).`
- `BLOCKED: Breaking binary ABI (.api), destructive DB schema contraction, or unrequested build-tool/framework migration requires explicit approval.`
- `BLOCKED: External Maven Central Portal publication or deployment requires explicit release authorization.`

## Procedure

1. **Inspect repository reality before editing.** Read root and module `settings.gradle.kts`,
   `build.gradle.kts`, `gradle/libs.versions.toml`, `build-logic/` (or `pom.xml`),
   `gradle.properties`, `.editorconfig`, `detekt.yml`, Flyway migrations, and affected
   tests. Confirm the active wrapper and JDK (`./gradlew --version` or `./mvnw -v` and
   `java -version`) rather than trusting manifest claims alone.
2. **Consult the relevant passive guide(s).** Open only the 1-hop `reference/*.md` files
   needed for the task's actual domains (for example,
   `kotlin-style-guide -> reference/errors-and-resource-safety.md`,
   `kotlin-enterprise-architecture-guide -> reference/databases-and-migrations.md`,
   `kotlin-tooling-guide -> reference/gradle-and-workspaces.md`, or
   `kotlin-testing-guide -> reference/enterprise-spring-and-ktor-testing.md`).
3. **Honor brownfield conventions or apply greenfield defaults.** Preserve an existing
   repository's build tool (Gradle vs. Maven), Kotlin version floor, framework (Spring
   Boot 4/3.x, Ktor 2/3, Exposed 0.x/1.x, Hibernate/jOOQ), formatter, test runner (JUnit
   vs. Kotest), and binary ABI unless migration is explicitly requested. For greenfield
   projects, default to **Kotlin 2.5+ (K2)**, **Gradle 9+ Kotlin DSL (`./gradlew`)**,
   **Ktor 3.x + `kotlinx.serialization`**, **Exposed 1.x (`org.jetbrains.exposed.v1.*`) +
   Flyway**, **Clikt 5.x**, **JUnit 5 + AssertK + `kotlinx-coroutines-test` + Turbine +
   Testcontainers 2.0**, and **Kover**.
4. **Implement clean, bounded Kotlin production and test changes.** Default to `internal`/
   `private` visibility, model domain states with sealed types and immutable values, seal
   Java platform types at boundaries, never swallow `CancellationException`, inject
   `CoroutineDispatcher`s and `Clock`s via constructors, and pair every behavior change
   with deterministic tests (reproducing defects first on bugfixes).
5. **Reconcile dependencies, migrations, Dockerfiles, or library artifacts when in scope.**
   Keep coordinates centralized in `libs.versions.toml` / BOMs, verify clean dependency
   resolution (single SLF4J binding, no duplicate classes), write expand-contract Flyway
   migrations, and verify published JVM libraries via `publishToMavenLocal` + clean
   consumer checks before release.
6. **Run the full applicable verification ladder via the project wrapper and fix scoped failures.**
   Execute configured checks in order:
   - Formatting & static analysis: `./gradlew spotlessCheck detekt` or
     `./gradlew ktlintCheck detekt` (or `./mvnw spotless:check`)
   - Fast unit, ABI, & architecture checks: `./gradlew test` (plus `checkKotlinAbi` when
     configured; or `./mvnw test`)
   - Full integration & coverage verification (when touched): `./gradlew check` (plus
     `koverVerify` when configured) or `./gradlew integrationTest` (or `./mvnw verify`)
     with Testcontainers 2.0
   - Packaging & container checks (when touched): `./gradlew installDist` / `bootJar` /
     `publishToMavenLocal` or `docker build` smoke test.
   Distinguish scoped passes from pre-existing unrelated failures or unavailable Docker
   daemons; report `PARTIAL` when an external runtime gap prevents running integration tests.

## Gotchas

- **Always invoke the committed wrapper (`./gradlew` or `./mvnw`):** Host binaries often
  mismatch Gradle 9+ / Kotlin 2.x plugin requirements.
- **Exposed 1.x versioned imports:** Greenfield Exposed 1.x uses `org.jetbrains.exposed.v1.*`
  packages, NOT legacy 0.x `org.jetbrains.exposed.sql.*`.
- **Clikt 5.x breaking API:** `.main()` and `.parse()` require extension imports from
  `com.github.ajalt.clikt.core`, and `help` / `invokeWithoutSubcommand` are overridden
  members rather than constructor arguments.
- **Hibernate JPA entities in Kotlin:** Never use `data class` on `@Entity`; apply
  `kotlin-jpa` and write proxy-safe `equals`/`hashCode`.
- **Silent concurrency and nullability traps:** Never swallow `CancellationException` in
  `runCatching` or broad `catch`; always seal unannotated Java platform types (`T!`) and
  propagate `MDCContext()` across coroutine suspension boundaries.
- **Testcontainers vs. Docker availability:** Never downgrade Postgres integration tests
  to H2 when Docker is absent; report `PARTIAL` honestly.

## Expected Output

Return the canonical worker result envelope (`schemas/worker-result.schema.json`) with a
concise `## Deliverable` summarizing behavioral, architectural, tooling, or test changes,
modified paths, active JDK/wrapper, exact verification commands run with results, and any
remaining gaps or pre-existing unrelated failures.
