---
name: enterprise-java-writer
description: "Use when creating, modifying, refactoring, testing, upgrading, configuring quality/dependencies, containerizing, or packaging any user Java application, service, CLI, or library."
selection:
  role: owner
  tags:
    actions: [write Java code, write Java tests, configure Maven or Gradle, manage Java dependencies, upgrade Java project, package JVM library]
    inputs: [Java project, Maven or Gradle project, feature or bugfix request, legacy Java upgrade request]
    outputs: [enterprise Java implementation, verified JUnit tests, build and quality evidence]
    topics: [enterprise Java, Java 25, Maven, Gradle, Spring Boot, Hibernate, JUnit, Testcontainers, JSpecify, NullAway, Docker]
    environments: [Java application, Java service, Java CLI, JVM library]
    constraints: [Java-only scope, bounded authorized changes, verify via wrapper locally, respect existing project conventions]
  use_when:
    - "a request builds, edits, tests, lints, upgrades, manages dependencies for, containerizes, or packages a user Java project"
  not_for:
    - "planning or decomposing a Java project without edits (use java-domain-planning)"
    - "Kotlin JVM (use enterprise-kotlin-writer), Android Kotlin (use android-kotlin-writer), or Scala/Groovy apps"
    - "creating or editing OpenCode repository helper scripts under scripts/ (use skill-script-*-writer)"
class: operation
---

# Enterprise Java Writer

Single operational owner for Java-only user applications, services, CLIs, libraries, and
multi-module repositories targeting **Java 25 LTS** (greenfield default) and **Java 17/21
LTS** (plus Java 8+ legacy upgrade paths). Infers scope directly from the request or task
packet (greenfield Maven scaffold, feature/bugfix + tests, Hibernate/Flyway persistence,
Spring Boot / Jakarta EE / Quarkus / Micronaut / plain Java services, legacy JDK/Jakarta
migrations, static analysis/CI setup, Dockerfiles, or Maven Central packaging) — no mode
flag or cross-skill handoff is required.

Scope is strictly **Java-only** (`.java`, Maven `pom.xml`/`.mvn/`, Gradle brownfield
builds, configs, SQL migrations, and Dockerfiles). Kotlin, Scala, Groovy application code,
and Android apps are out of scope.

## Passive Guides By Domain

This skill stays intentionally thin; all deep standards live in four orthogonal passive
documentation guides. Use guides assigned in the task packet, or load an additional guide
via the `skill` tool when execution genuinely requires it (and record it in
`skillsLoaded.documentation`):

- **`java-style-guide`:** Code-level craft — package-by-feature visibility, Data-Oriented
  Programming (`record`s, `sealed` ADTs, exhaustive `switch`), JSpecify 1.0 nullability,
  `var` discipline, Streams/Gatherers, JLS Ch. 13 binary compatibility, `Serializable`
  hazards, exception/resource safety, concurrency/SLF4J idioms, `///` Markdown Javadoc,
  code-level JUnit/AssertJ craft, and anti-LLM-slop rules.
- **`java-architecture-guide`:** High-level design — modular monolith layout, Picocli +
  GraalVM Native Image CLIs, Spring Boot 4 (and 3.5 / Jakarta EE / Quarkus / Micronaut /
  plain Java) APIs, Hibernate 7 / JPA + Flyway persistence, outbox/Kafka/ShedLock workers,
  Virtual Threads (`JEP 491`) & GC/Leyden AOT/JFR runtime mechanics, SLF4J/Micrometer/OTel
  observability, OWASP/Spring Security/Docker, and Java 8 → 25 legacy migrations.
- **`java-tooling-guide`:** Tooling & delivery — Maven 3.9/4.0 (greenfield default) and
  Gradle 9 (brownfield parity), BOMs & stdlib-first dependencies, `javac` + JSpecify/Error
  Prone/NullAway, Spotless + Palantir Java Format / Checkstyle / OpenRewrite, library &
  app packaging, CI, and Maven Central Portal publishing.
- **`java-testing-guide`:** High-level test architecture — Surefire `*Test` vs. Failsafe
  `*IT`, JUnit 6/5/Vintage, Mockito `@{argLine}` + `-javaagent`, Spring TestContext
  caching & Boot 4 `@MockitoBean`/`MockMvcTester`/`RestTestClient`, Testcontainers 2.0 +
  Hibernate N+1 (`datasource-proxy`), WireMock 3, ArchUnit `FreezingArchRule`, PITest,
  JMH, and multi-module JaCoCo aggregation.

## Blocked Conditions

Return `BLOCKED:` before side effects only for genuine blockers:

- `BLOCKED: Missing target project or actionable behavior — specify the repository and requested outcome.`
- `BLOCKED: Request targets Kotlin, Scala, Groovy application code, or Android outside Java-only scope.`
- `BLOCKED: Missing required JDK, build wrapper, or Docker daemon (<tool>) and installing it is outside scope.`
- `BLOCKED: Breaking binary/public API, destructive DB schema contraction, or unrequested build-tool/framework migration requires explicit approval.`
- `BLOCKED: External Maven Central Portal publication or deployment requires explicit release authorization.`

## Procedure

1. **Inspect repository reality before editing.** Read root and module `pom.xml` (plus
   `.mvn/jvm.config`, `.mvn/maven.config`) or Gradle files (`settings.gradle*`,
   `build.gradle*`, `gradle/libs.versions.toml`), `.java-version`/`.sdkmanrc`/`.tool-versions`,
   existing package layout, Spotless/Checkstyle/Error Prone config, Flyway migrations, and
   affected tests. Confirm the active wrapper and JDK (`./mvnw -v` or `./gradlew --version`
   and `java -version`) rather than trusting manifest claims alone.
2. **Consult the relevant passive guide(s).** Open only the 1-hop `reference/*.md` files
   needed for the task's actual domains (for example,
   `java-style-guide -> reference/data-modeling-and-boundaries.md`,
   `java-architecture-guide -> reference/databases-and-migrations.md`,
   `java-tooling-guide -> reference/build-tools-and-workspaces.md`, or
   `java-testing-guide -> reference/spring-testing-and-context-caching.md`).
3. **Honor brownfield conventions or apply Maven + Java 25 greenfield defaults.** Preserve
   an existing repository's build tool (Maven vs. Gradle), JDK LTS baseline, framework,
   ORM/SQL stack, formatter, Javadoc style (`/**` vs. `///`), and public JLS Ch. 13 binary
   API unless migration is explicitly authorized. For greenfield projects, default to
   **Java 25 LTS**, **Maven** (`./mvnw`, Maven 3.9 LTS / 4.0 ready), **Spring Boot 4** +
   **Hibernate 7 / Spring Data JPA + Flyway**, **JSpecify 1.0 + Error Prone + NullAway**,
   **Spotless (Palantir Java Format)**, **JUnit 6 + AssertJ + Testcontainers 2.0**, and
   package-by-feature capabilities under `src/main/java/<base.pkg>/<capability>/` with
   `package-info.java` (`@NullMarked`).
4. **Implement clean, bounded Java production and test changes.** Keep classes cohesive
   (~50–250 lines), default to package-private visibility, validate untrusted edge inputs
   into immutable `record`s / sealed ADTs, inject dependencies via constructors (never
   `@Autowired` field injection), guard Hibernate entities (`LAZY` `*ToOne`, `SEQUENCE`
   IDs, proxy-safe `equals`/`hashCode`, `open-in-view=false`), and pair every behavior
   change with deterministic JUnit/AssertJ tests (reproducing defects first on bugfixes).
5. **Reconcile dependencies, migrations, Dockerfiles, or library artifacts when in scope.**
   Keep versions centralized in BOMs/`<dependencyManagement>` (or `libs.versions.toml`),
   verify clean `dependency:tree` (no duplicate classes or SLF4J bridge loops), write
   expand-contract Flyway SQL migrations, and verify library JARs against an isolated
   consumer project outside the reactor before release.
6. **Run the full applicable verification ladder via the project wrapper and fix scoped failures.**
   Execute configured checks in order:
   - Formatting & static analysis: `./mvnw spotless:check` (or `./gradlew spotlessCheck`)
     and compilation with Error Prone / NullAway / `-Werror` (`./mvnw test-compile`)
   - Fast unit & architecture tests: `./mvnw test` (`*Test`, ArchUnit)
   - Full integration & coverage verification (when touched): `./mvnw verify` (`*IT` via
     Failsafe + Testcontainers 2.0 + JaCoCo `check`/`report-aggregate` — never stop at
     `integration-test`, which skips failure enforcement)
   - Security, artifact, & container checks (when touched): enforcer/dependency-tree check,
     SBOM/CVE audit, clean consumer install smoke test, or `docker build` smoke test.
   Distinguish scoped passes from pre-existing unrelated failures or unavailable checks
   (e.g., no Docker daemon for Testcontainers); report `PARTIAL` only if an external
   blocker prevents a clean pass.

## Gotchas

- **Always invoke the project wrapper (`./mvnw` or `./gradlew`):** System `mvn`/`gradle`
  often mismatches the repo's required Maven 3.9/4.0 or Gradle 9 runtime and breaks plugins.
- **Maven `@{argLine}` vs. `${argLine}` silently zeros JaCoCo coverage:** Always use late
  evaluation `@{surefireArgLine}` / `@{failsafeArgLine}` when adding Mockito's JDK 21+
  `-javaagent` flag to Surefire/Failsafe.
- **Jackson 3 coexistence trap in Spring Boot 4:** Core Jackson moved to `tools.jackson.*`
  while `jackson-annotations` stayed in `com.fasterxml.jackson.annotation.*`; DTOs compile
  while legacy `ObjectMapper` beans and custom serializers silently stop applying.
- **Hibernate traps:** `GenerationType.IDENTITY` silently disables JDBC insert batching,
  `*ToOne` defaults to `EAGER`, `@Transactional` self-invocation bypasses Spring proxies,
  and Hibernate 7 `StatelessSession` requires explicit `setJdbcBatchSize(n)`.
- **Spring TestContext cache thrashing:** Distinct `@MockitoBean` combinations,
  `@TestPropertySource`, or `@DirtiesContext` multiply full Spring context restarts; keep
  context configurations uniform across `*IT` classes.

## Expected Output

Return the canonical worker result envelope (`schemas/worker-result.schema.json`) with a
concise `## Deliverable` summarizing behavioral, architectural, tooling, or test changes,
modified paths, active JDK/build wrapper, exact verification commands run with results,
and any remaining gaps or pre-existing unrelated failures.
