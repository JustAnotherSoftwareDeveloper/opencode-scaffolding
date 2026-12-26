---
name: java-domain-planning
description: "Use as a passive planning router for Java projects: maps Java workflows (project setup, CLI, web service/Docker, features, legacy upgrades, tests, tooling, packaging) to slice order, contracts, enterprise-java-writer, and passive Java guides."
selection:
  role: reference
  tags:
    actions: [plan Java project, route Java workflow, slice Java tasks]
    inputs: [Java project request, Java architecture goal, legacy Java upgrade request]
    outputs: [Java workflow route, Java slice plan, skill assignments]
    topics: [Java domain planning, Maven, Gradle, Spring Boot, Hibernate, Java workflows, skill routing]
    environments: [Java application, Java service, Java CLI, JVM library]
    constraints: [passive planning reference, Java-only scope, no side effects]
  use_when:
    - "a request plans, decomposes, or architects work in a Java project"
  not_for:
    - "editing Java files, running Maven or Gradle commands, or writing OpenCode repo scripts"
    - "Kotlin or Android planning (use kotlin-domain-planning), or Scala/Groovy application planning"
  supports: [breakdown-tasks, plan-writer, proposal]
class: planning
---

# Java Domain Planning Router

Passive workflow router for planning and decomposing work in user Java applications,
services, CLIs, libraries, and multi-module repositories. Pair this router with
`task-contract` for generic slicing and handoff rules, and with
`planning-pipeline-architecture` for upstream stage selection.

Scope is strictly **Java-only** (`.java`, Maven `pom.xml`/`.mvn/`, Gradle brownfield
builds, configs, SQL migrations, and Dockerfiles). Kotlin, Scala, Groovy application
authoring, and Android projects are out of scope; OpenCode's centralized repo scripts
under `scripts/` belong to `skill-script-*-writer`.

## Java Skill Family Map

Assign user Java execution tasks to one operational owner plus the **1–2 passive
documentation guides** matching the slice's abstraction level (within `task-contract`'s
0–2 documentation cap):

- **`enterprise-java-writer` (`operation`):** Sole operational owner for user Java
  projects — handles greenfield setup, production code, tests, quality gates, Maven/Gradle
  dependency changes, Dockerfiles, legacy upgrades, and library distribution verification.
- **`java-style-guide` (`documentation`):** Code-level enterprise Java craft —
  package-by-feature visibility, Data-Oriented Programming (`record`s, `sealed` ADTs,
  exhaustive `switch`), JSpecify 1.0 nullability, `var` discipline, Streams/Gatherers,
  binary compatibility, resource safety, concurrency/SLF4J idioms, `///` Markdown Javadoc,
  code-level JUnit/AssertJ craft, and anti-LLM-slop patterns.
- **`java-architecture-guide` (`documentation`):** High-level JVM system architecture —
  modular monolith package boundaries, Picocli + GraalVM Native Image CLIs, Spring Boot 4
  (and 3.5 / Jakarta EE / Quarkus / Micronaut / plain Java) APIs, Hibernate 7 / JPA +
  Flyway persistence, outbox/Kafka/ShedLock workers, Virtual Threads (`JEP 491`) & GC/AOT
  runtime mechanics, SLF4J/Micrometer/OTel observability, OWASP/Spring Security/Docker,
  and Java 8 → 17/21/25 legacy modernization.
- **`java-tooling-guide` (`documentation`):** Toolchain, dependency governance, and
  delivery — Maven 3.9/4.0 (greenfield default) and Gradle 9 (brownfield parity), BOMs &
  stdlib-first dependency hygiene, `javac` + JSpecify/Error Prone/NullAway, Spotless +
  Palantir Java Format / Checkstyle / OpenRewrite, library/app packaging, CI, and Maven
  Central Portal publishing.
- **`java-testing-guide` (`documentation`):** High-level Java test suite architecture —
  Surefire `*Test` vs. Failsafe `*IT`, JUnit 6/5/Vintage, Mockito `@{argLine}` +
  `-javaagent`, Spring TestContext caching & Boot 4 `@MockitoBean`/`MockMvcTester`/
  `RestTestClient`, Testcontainers 2.0 + Hibernate N+1 (`datasource-proxy`), WireMock 3,
  ArchUnit `FreezingArchRule`, PITest, JMH, and multi-module JaCoCo aggregation.

## Quick Workflow Routing

Route each workflow slice to `enterprise-java-writer` plus these default passive guides:

- **Setting up a new Java project:** `java-tooling-guide` + `java-architecture-guide`
- **Building a CLI application:** `java-architecture-guide` + `java-style-guide` (use
  `java-tooling-guide` on GraalVM Native Image / `jlink` / JReleaser slices)
- **Building a web service, API, or worker (with Docker):** `java-architecture-guide` +
  `java-style-guide` (use `java-testing-guide` on Testcontainers/contract test slices)
- **Adding or modifying functionality (feature, bugfix, refactor):** `java-style-guide`
  (add `java-architecture-guide` when adding a capability boundary, Hibernate/migration
  change, or adapter seam)
- **Upgrading a legacy Java estate (Java 8/11/17, Jakarta, Boot 3 → 4):**
  `java-architecture-guide` + `java-tooling-guide` (swap in `java-style-guide` when
  modernizing source code or Jackson 2 → 3 customizers)
- **Architecting or expanding a test suite:** `java-testing-guide` + `java-style-guide`
- **Managing dependencies, static analysis, or CI gates:** `java-tooling-guide`
- **Packaging and distributing a JVM library:** `java-tooling-guide` (add
  `java-style-guide` when defining or verifying JLS Ch. 13 binary/API contracts)

## Default Precedence And Layout Posture

- **Brownfield first:** Preserve an existing repository's build tool (Maven vs. Gradle),
  JDK LTS floor (Java 17/21/25), framework (Spring Boot 3.x/4.x, Jakarta EE, Quarkus,
  Micronaut, plain Java), ORM/SQL stack, formatter, and binary API contracts unless
  migration is explicitly requested.
- **Greenfield default:** Use **Java 25 LTS** + **Maven** (`./mvnw`, Maven 3.9 LTS with
  Maven 4.0 readiness) + **Spring Boot 4** + **Hibernate 7 / Spring Data JPA + Flyway** +
  **JSpecify 1.0 + Error Prone + NullAway** + **Spotless (Palantir Java Format)** +
  **JUnit 6 / AssertJ / Testcontainers 2.0**, organized as package-by-feature modules
  under `src/main/java/<base.pkg>/<capability>/` with package-private internals and
  `package-info.java` (`@NullMarked`).

## Reference Files

- [Workflow Routes](reference/workflow-routes.md) — Concrete vertical slice order,
  per-slice guide assignments, shared contracts, and verification ladders for all Java
  workflows.
- [Request Decompression And Contracts](reference/request-decompression-and-contracts.md) —
  Unpacking ambiguous Java requests into concrete scope boundaries, Java's six artifact
  and evidence layers, and what Java task contracts must pin.
