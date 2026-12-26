---
name: kotlin-enterprise-architecture-guide
description: "Use as passive guidance for Enterprise JVM Kotlin system architecture: modular monolith layout, Clikt 5.x CLIs, Ktor 3.x and Spring Boot 4 web services, Exposed 1.x and Hibernate 7/Flyway persistence, background workers, Coroutines vs. Virtual Threads JVM runtime, OpenTelemetry/MDCContext observability, OWASP security and Dockerfiles, and Java-to-Kotlin migrations."
selection:
  role: reference
  tags:
    actions: [architect Kotlin service, design Ktor service, design Spring Boot Kotlin service, design Exposed persistence, design Clikt CLI, containerize Kotlin app, migrate Java to Kotlin]
    inputs: [Kotlin backend architecture requirements, service or CLI design, database or Docker requirements]
    outputs: [Enterprise JVM Kotlin architecture guidance]
    topics: [Kotlin JVM architecture, Ktor 3, Exposed 1, Clikt 5, Spring Boot 4, Hibernate 7, Flyway, Transactional Outbox, Coroutines, Virtual Threads, OpenTelemetry, Docker]
    environments: [Kotlin JVM service, Kotlin CLI, Kotlin worker, Kotlin library, Docker]
    constraints: [passive reference, Enterprise JVM Kotlin scope, preserve existing brownfield architecture unless migrating]
  use_when:
    - "designing Kotlin JVM layout, Clikt CLIs, Ktor/Spring services, Exposed/Hibernate DBs, workers, observability, or Docker"
  not_for:
    - "Android Compose, Navigation 3, Hilt/Metro, Room, or WorkManager architecture (use kotlin-android-architecture-guide)"
    - "code-level Kotlin idioms, coroutines style, or JPA entity style (use kotlin-style-guide)"
    - "Gradle, Maven, detekt, Kover, packaging, or Maven Central publishing (use kotlin-tooling-guide)"
    - "test suite setup, Ktor/Spring test slices, Testcontainers, or WireMock (use kotlin-testing-guide)"
    - "pure Java application architecture (use java-architecture-guide) or KMP iOS/JS/Wasm targets"
  supports: [enterprise-kotlin-writer]
class: documentation
---

# Enterprise Kotlin Architecture Guide

Passive architectural reference for designing production-grade **Enterprise JVM Kotlin**
services, CLIs, background workers, libraries, and containers — defaulting to **Kotlin
2.5+ (K2)**, **Ktor 3.x + `kotlinx.serialization`**, **Exposed 1.x (`org.jetbrains.exposed.v1.*`)
+ Flyway**, and **Clikt 5.x** on greenfield projects, with first-class **Spring Boot 4**
(JSpecify, Coroutines, Virtual Threads, Jackson 3, Hibernate 7 / `kotlin-jpa`) and jOOQ
brownfield parity.

Preserve an existing repository's framework (Spring Boot 3.x/4.x, Ktor 2/3, Micronaut),
persistence layer (Exposed 0.x/1.x, JPA/Hibernate, jOOQ), and module layout unless
migration is explicitly requested. For code-level Kotlin and JPA interop craft, pair with
`kotlin-style-guide -> reference/jvm-interop-and-framework-style.md`; for Gradle/Maven
build wiring, see `kotlin-tooling-guide -> reference/enterprise-maven-and-plugins.md`.

## Reference Files

- [Project Layout And Composition](reference/project-layout-and-composition.md) —
  Package-by-feature modular monoliths, hexagonal dependency inversion, Gradle
  multi-module boundaries, manual Ktor composition vs. Koin/Spring DI, and library API/SPI
  layout.
- [CLI Architecture](reference/cli-architecture.md) — `clig.dev`-aligned **Clikt 5.x**
  CLIs (`com.github.ajalt.clikt:clikt`, `CoreCliktCommand` / `CliktCommand` /
  `SuspendingCliktCommand`, extension imports `com.github.ajalt.clikt.core.{main,parse}`,
  overridden `help`/`invokeWithoutSubcommand`), exit codes, `stdout`/`stderr` separation,
  and distribution.
- [Web Services And APIs](reference/web-services-and-apis.md) — **Ktor 3.x** greenfield
  default (typed `Resources`, `ContentNegotiation` with `kotlinx.serialization`,
  `StatusPages` RFC 9457 Problem Details, structured health probes, graceful shutdown)
  and **Spring Boot 4** parity (JSpecify null safety, Coroutines + Virtual Threads,
  Jackson 3, `RestClient`/HTTP interfaces).
- [Databases And Migrations](reference/databases-and-migrations.md) — **Exposed 1.x**
  greenfield default (`org.jetbrains.exposed:{exposed-core,exposed-jdbc,exposed-r2dbc,
  exposed-spring-boot4-starter}` with `org.jetbrains.exposed.v1.*` packages vs. 0.x
  `org.jetbrains.exposed.sql.*`) + **Flyway**, plus **Hibernate 7 / Spring Data JPA**
  (`kotlin-jpa`, non-data entities, N+1/batching) and **jOOQ** parity.
- [Background Workers And Resilience](reference/background-workers-and-resilience.md) —
  Transactional Outbox, idempotent Kafka/RabbitMQ consumers + DLTs, ShedLock distributed
  scheduling, coroutine backpressure (`Semaphore`/bounded `Channel`), retries/timeouts,
  and graceful `SIGTERM` drain.
- [Coroutines And JVM Runtime](reference/coroutines-and-jvm-runtime.md) — Choosing
  Kotlin Coroutines vs. Java 21/25 Virtual Threads, dispatcher sizing (`Dispatchers.IO`
  vs. blocking JDBC pools), `CoroutineContext` propagation, GC/Compact Object Headers,
  and container memory accounting.
- [Observability And Logging](reference/observability-and-logging.md) — Structured JSON
  logging (`SLF4J 2.x` / `kotlin-logging`), OpenTelemetry + `MDCContext` coroutine
  propagation, Micrometer/Ktor metrics, PII redaction, and JFR diagnostics.
- [Security, Config, And Docker](reference/security-config-and-docker.md) — Typed
  fail-fast configuration (Hoplite/Ktor config/Spring `@ConfigurationProperties`),
  OAuth2/OIDC JWT auth, OWASP JVM defenses, and multi-stage `eclipse-temurin` Dockerfiles.
- [Java Interop And Migrations](reference/java-interop-and-migrations.md) — Incremental
  Java-to-Kotlin adoption, Exposed 0.x → 1.x, Clikt 4 → 5, Ktor 2 → 3, and Spring Boot
  3 → 4 / Jackson 2 → 3 upgrade playbooks.
