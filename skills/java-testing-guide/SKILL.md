---
name: java-testing-guide
description: "Use as passive guidance for enterprise Java test suite architecture: Surefire and Failsafe layers, JUnit 6 and Vintage migrations, Spring TestContext caching and Boot 4 MockMvcTester/RestTestClient/@MockitoBean, Testcontainers 2.0 and Hibernate N+1 query assertions, WireMock 3 and contract tests, ArchUnit, PITest, JMH, and multi-module JaCoCo coverage."
selection:
  role: reference
  tags:
    actions: [architect Java tests, design JUnit suite, configure Spring tests, configure Testcontainers, configure JaCoCo coverage]
    inputs: [Java test suite, Spring Boot test suite, integration test requirements, coverage config]
    outputs: [enterprise Java test architecture guidance]
    topics: [JUnit 6, Spring Boot testing, TestContext caching, Testcontainers 2.0, Hibernate N+1, WireMock 3, ArchUnit, PITest, JMH, JaCoCo]
    environments: [Java application, Java service, Java CLI, JVM library]
    constraints: [passive reference, Java-only scope, preserve existing suite conventions unless migrating]
  use_when:
    - "architecting a Java test suite, Spring tests, Testcontainers, WireMock, ArchUnit, PITest, JMH, or JaCoCo coverage"
  not_for:
    - "code-level AssertJ, exception checks, or single-test craft (use java-style-guide)"
    - "Maven, Gradle, Error Prone, Spotless, or library packaging config (use java-tooling-guide)"
    - "high-level production Spring Boot, Hibernate, CLI, or Docker architecture (use java-architecture-guide)"
    - "Kotlin or Android test suites (use kotlin-testing-guide), or Scala/Groovy testing"
  supports: [enterprise-java-writer]
class: documentation
---

# Enterprise Java Testing Architecture Guide

Passive architectural reference for designing fast, deterministic, high-signal Java test
suites across **JUnit 6 / JUnit 5**, **Maven Surefire & Failsafe** (plus Gradle
`jvm-test-suite`), **Spring Boot 4 / 3.5**, **Hibernate 7 + Testcontainers 2.0**,
**WireMock 3**, **ArchUnit**, **PITest**, **JMH**, and **JaCoCo**.

For code-level test craft (AAA readability, AssertJ assertions, verified fakes over
Mockito sprawl, `@ParameterizedTest`, deterministic clocks), load `java-style-guide` and
consult `java-style-guide -> reference/testing-best-practices.md`.

## Reference Files

- [Test Architecture And Layers](reference/test-architecture-and-layers.md) — Maven
  Surefire (`*Test`) vs. Failsafe (`*IT` + `verify` enforcement) and Gradle
  `jvm-test-suite`, JUnit 6/5 & JUnit Vintage (JUnit 4 migration), JUnit Extension model,
  `@Tag`/`@TestFactory`, and Mockito 5 static `-javaagent` + `@{argLine}` (`JEP 451`).
- [Spring Testing And Context Caching](reference/spring-testing-and-context-caching.md) —
  Spring TestContext cache-key discipline (eliminating `@DirtiesContext` and `@MockitoBean`
  thrashing), Spring Boot 4 `@MockitoBean`/`@MockitoSpyBean`/`@TestBean` (replacing removed
  `@MockBean`), `MockMvcTester` vs. `RestTestClient`, `@DataJpaTest` H2-replacement guard,
  Spring Security auth tests, Spring Modulith `@ApplicationModuleTest`, and dev/test
  Testcontainers parity.
- [Databases, Hibernate, And Messaging](reference/databases-hibernate-and-messaging.md) —
  Testcontainers Java 2.0 (`testcontainers-*` naming, explicit images, singleton
  container, `@ServiceConnection`), real PostgreSQL + Hibernate 7 + Flyway integration
  tests, the `@Transactional` test trap, runtime SQL N+1 query-count assertions via
  `datasource-proxy`, and Kafka/RabbitMQ broker testing.
- [HTTP Mocks And Wire Seams](reference/http-mocks-and-wire-seams.md) — WireMock 3+
  programmatic `@RegisterExtension WireMockExtension` (`.dynamicPort()`, stub reset,
  fault/latency injection), Pact JVM, Spring Cloud Contract, OpenAPI validation, and
  Jackson 2 → 3 wire contract snapshots.
- [Fixtures, Factories, And Isolation](reference/fixtures-factories-and-isolation.md) —
  Fluent Test Data Builders, Object Mothers, Instancio & Datafaker, `@TempDir`,
  `PER_METHOD` vs. `PER_CLASS` lifecycle safety, `Clock.fixed`, and flaky-test triage.
- [Concurrency, CLI, And Architecture Testing](reference/concurrency-cli-and-architecture-testing.md) —
  Awaitility + latches (banning `Thread.sleep`), JUnit parallel execution + `@ResourceLock`,
  in-process Picocli + subprocess/native CLI testing, and ArchUnit package/cycle checks
  with `FreezingArchRule` for brownfield estates.
- [Property, Mutation, And Benchmark Testing](reference/property-mutation-and-benchmark-testing.md) —
  Property-based testing (explicit `jqwik >= 1.10` anti-AI payload warning → pin `1.9.3`
  or use `QuickTheories`/parameterized invariants), unit-scoped PITest mutation testing,
  and JMH microbenchmarking (never naive `nanoTime()` loops or WireMock inside JMH).
- [Coverage And CI Verification](reference/coverage-and-ci-verification.md) — Multi-module
  Maven JaCoCo (`prepare-agent` + `prepare-agent-integration`, `@{argLine}`, dedicated
  last-ordered `coverage-report` aggregator submodule, branch thresholds), denominator
  hygiene, Gradle `jacoco-report-aggregation`, JUnit 6 JFR listener, and CI matrices.
