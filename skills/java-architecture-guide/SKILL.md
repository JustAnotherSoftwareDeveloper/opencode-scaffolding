---
name: java-architecture-guide
description: "Use as passive guidance for enterprise Java system architecture: modular monolith package layout, Picocli CLIs, Spring Boot 4 and non-Spring services, Hibernate 7 and Flyway persistence, outbox/Kafka/ShedLock workers, Virtual Threads and JVM runtime mechanics, SLF4J/Micrometer/OpenTelemetry, OWASP security and Dockerfiles, and legacy Java migrations."
selection:
  role: reference
  tags:
    actions: [architect Java system, design Spring Boot service, design Hibernate persistence, design Java CLI, containerize Java app, migrate legacy Java]
    inputs: [Java architecture requirements, service or CLI design, container or migration requirements]
    outputs: [enterprise Java architecture guidance]
    topics: [Java architecture, Spring Boot 4, Hibernate 7, Flyway, Picocli, Virtual Threads, JVM runtime, OpenTelemetry, Docker, legacy Java migration]
    environments: [Java application, Java service, Java CLI, JVM library, Docker]
    constraints: [passive reference, Java-only scope, preserve existing brownfield architecture unless migrating]
  use_when:
    - "designing Java layout, CLIs, web services, Hibernate, workers, runtime, observability, security, Docker, or legacy upgrades"
  not_for:
    - "code-level Java syntax, records, JSpecify, Streams, Javadoc, or unit-test craft (use java-style-guide)"
    - "Maven, Gradle, Error Prone, Spotless, packaging, or Maven Central publishing commands (use java-tooling-guide)"
    - "high-level JUnit 6, Spring TestContext caching, Testcontainers, WireMock, or JaCoCo setup (use java-testing-guide)"
    - "Kotlin JVM/Android architecture (use kotlin-*-architecture-guide), or Scala/Groovy apps"
  supports: [enterprise-java-writer]
class: documentation
---

# Enterprise Java Architecture Guide

Passive architectural reference for designing production-grade Java applications, CLIs,
web services, Hibernate persistence layers, background workers, libraries, and containers
— defaulting to **Java 25 LTS**, **Spring Boot 4**, and **Hibernate 7 / Spring Data JPA +
Flyway** on greenfield services, with explicit parity for brownfield Spring Boot 3.5,
Jakarta EE, Quarkus, Micronaut, plain Java, and Java 8+ legacy estates.

In brownfield repositories, preserve the existing module layout, framework, persistence
stack, and deployment model unless migration is explicitly authorized.

## Reference Files

- [Project Layout And Composition](reference/project-layout-and-composition.md) —
  Package-by-feature modular monolith (`src/main/java/<base>/<capability>/`), inward
  hexagonal dependency direction, Spring Modulith / ArchUnit enforcement, constructor DI,
  multi-module Maven/Gradle boundaries, and library API/SPI layout.
- [CLI Architecture](reference/cli-architecture.md) — `clig.dev`-aligned Picocli CLIs
  (`picocli-codegen`, testable `CommandLine.execute()`, `IExecutionExceptionHandler`,
  `stdout` JSON vs. `stderr`, `NO_COLOR`/TTY, `System.exit` only in `main`), GraalVM
  Native Image (`--no-fallback`, tracing agent, `META-INF/native-image`), and `jlink`/
  JReleaser distribution.
- [Web Services And APIs](reference/web-services-and-apis.md) — Spring Boot 4 (and 3.5
  LTS brownfield): Servlet 6.1 (Tomcat 11 / Jetty 12.1; Undertow dropped) + virtual
  threads, thin controllers + record DTOs, Jackson 3 (`tools.jackson`) vs. 2 coexistence,
  native API versioning, RFC 9457 `ProblemDetail`, `RestClient` / HTTP Service Clients,
  Actuator probes, graceful shutdown, keyset pagination, plus Jakarta EE / Quarkus /
  Micronaut / plain-Java patterns.
- [Databases And Migrations](reference/databases-and-migrations.md) — Hibernate 7 /
  Jakarta Persistence 3.2 + Spring Data JPA deep guide (HikariCP under virtual threads,
  `open-in-view=false`, `*ToOne(fetch = LAZY)`, N+1 / `@EntityGraph` / DTO `record`
  projections, avoiding `HHH90003004`, proxy-safe `equals`/`hashCode`, `SEQUENCE` vs.
  `IDENTITY` batching, Hibernate 7 `StatelessSession.setJdbcBatchSize()`, `@Version`
  locking, `@Transactional` traps), complementary jOOQ / Spring Data JDBC, and
  zero-downtime Flyway / Liquibase migrations.
- [Background Workers And Resilience](reference/background-workers-and-resilience.md) —
  Transactional Outbox (Spring Modulith Event Publication Registry / Debezium), Kafka /
  RabbitMQ / JMS idempotent consumers + DLTs, ShedLock / JobRunr / Quartz distributed
  scheduling, Spring Framework 7 `@Retryable`/`@ConcurrencyLimit` & Resilience4j, timed
  `Semaphore` backpressure, pooled HTTP timeouts, Caffeine caches, and `SIGTERM` drain.
- [Concurrency And Runtime Mechanics](reference/concurrency-and-runtime-mechanics.md) —
  Virtual Threads & `JEP 491` (Java 24/25 vs. Java 21 pinning + JFR `jdk.VirtualThreadPinned`),
  `ScopedValue` vs. `ThreadLocal`, `StructuredTaskScope` preview discipline, GC selection
  (G1, GenZGC, GenShenandoah), Compact Object Headers (`JEP 519`), Leyden AOT Cache,
  container RAM accounting, `jcmd`/JFR production diagnostics, leak taxonomy, and JPMS.
- [Observability And Logging](reference/observability-and-logging.md) — SLF4J 2.x +
  Logback structured JSON (Spring Boot native structured logging / Logstash encoder),
  SLF4J single-binding & bridge-loop prevention, Micrometer Observation API, OpenTelemetry
  Java (starter vs. agent, W3C propagation, Micrometer Context Propagation for virtual
  threads & MDC), PII redaction, and continuous production JFR.
- [Security, Config, And Docker](reference/security-config-and-docker.md) — Fail-fast
  `@ConfigurationProperties` records + `@Validated`, Spring Security stateless
  `SecurityFilterChain` + OAuth2/OIDC JWT + `@PreAuthorize`, OWASP Java defenses
  (deserialization ban, XXE, JPQLi/SQLi, Zip-Slip, SSRF, `MessageDigest.isEqual`, Java 25
  KDF API), and multi-stage `eclipse-temurin:25-jre` Dockerfiles (`-Djarmode=tools
  extract --layers --launcher`, `MaxRAMPercentage`, `CompactObjectHeaders`, Leyden AOT).
- [Legacy Modernization And Migrations](reference/legacy-modernization-and-migrations.md) —
  Phased Java 8 → 11 → 17 → 21 → 25 upgrade roadmap, non-blanket `javax.*` → `jakarta.*`
  migration, JDK 11 `JEP 320` removed modules, `--add-opens`, SLF4J bridge-loop fixes,
  Spring Boot 2/3 → 4 & Jackson 2 → 3 staged upgrades, and OpenRewrite automation.
