---
name: java-style-guide
description: "Use as passive guidance for enterprise Java source-code craft: package visibility, Data-Oriented Programming records and sealed types, JSpecify 1.0 nullability, var and Streams/Gatherers, binary compatibility, resource safety, concurrency and SLF4J idioms, Markdown Javadoc, JUnit/AssertJ craft, and anti-LLM-slop patterns."
selection:
  role: reference
  tags:
    actions: [write Java code, review Java code, refactor Java code]
    inputs: [Java source file, Java unit test, code review target]
    outputs: [enterprise Java source style guidance]
    topics: [Java style, records, sealed interfaces, JSpecify, NullAway, Streams, Javadoc, AssertJ, anti-slop]
    environments: [Java 25, Java 21, Java 17, JVM application, JVM library]
    constraints: [passive reference, Java-only scope, preserve existing repo conventions]
  use_when:
    - "writing, refactoring, or reviewing Java source files or unit tests at the code level"
  not_for:
    - "configuring Maven, Gradle, Spotless, Error Prone, CI, or library builds (use java-tooling-guide)"
    - "high-level Spring Boot, Hibernate, CLI, runtime, or Docker architecture (use java-architecture-guide)"
    - "high-level test layers, Spring TestContext caching, Testcontainers, or JaCoCo setup (use java-testing-guide)"
    - "Kotlin, Scala, Groovy application authoring, or Android development"
  supports: [enterprise-java-writer]
class: documentation
---

# Enterprise Java Style Guide

Passive code-level reference for writing maintainable, null-safe, binary-compatible Java
source code and unit tests targeting **Java 25 LTS** (greenfield default) and **Java
17/21 LTS** brownfield estates.

## Conflict Precedence

When conventions disagree inside a target repository, resolve in this order:

- **Public binary and source API contracts (JLS Ch. 13):** Never break an existing public
  method signature, serialized JSON/wire field, package name, or binary linkage for
  cosmetic style.
- **Repository toolchain configuration:** Follow the project's configured `javac` flags,
  Spotless/Palantir or Google formatter, Error Prone/NullAway, and Checkstyle rules before
  imposing external defaults.
- **Existing local conventions:** Match surrounding package style (including classic
  `/** ... */` Javadoc or Lombok in brownfield repos) unless refactoring is in scope.
- **Enterprise defaults below:** Apply these standards to all new code and greenfield
  capabilities.

## Reference Files

- [Package Structure And Visibility](reference/package-structure-and-visibility.md) —
  Package-by-feature encapsulation, minimizing accessibility (package-private and `final`
  by default), `package-info.java` with `@NullMarked`, small-class cohesion, import
  hygiene, and JPMS surface discipline.
- [Data Modeling And Boundaries](reference/data-modeling-and-boundaries.md) — Data-Oriented
  Programming (`record`s with defensive compact constructors, `sealed interface` ADTs,
  exhaustive `switch`), `enum`/`EnumSet`/`EnumMap`, `Optional` return-only rules,
  `BigDecimal` money, `java.time` + `Clock`, `Locale.ROOT` (Turkish-I bug), and Jackson 3
  vs. 2 / Jakarta Bean Validation edge DTOs.
- [Generics, Nullability, And Types](reference/generics-nullability-and-types.md) —
  JSpecify 1.0 (`@NullMarked`, `@Nullable`, `@NullUnmarked`) type-use syntax, NullAway
  ergonomics, Stuart Marks's `var` guidelines, PECS variance, zero raw types, pattern
  matching + unnamed variables (`_`), and `@Override`.
- [Collections, Streams, And APIs](reference/collections-streams-and-apis.md) —
  Unmodifiable collection null traps, `.toList()` vs. `Collectors.toList()`, defensive
  `Collectors.toMap`, Sequenced Collections, Stream Gatherers (`JEP 485`), loops vs.
  Streams, Flexible Constructor Bodies (`JEP 513`), JLS Ch. 13 binary compatibility,
  `Serializable` hazards, `equals`/`hashCode` (value objects vs. Hibernate proxies), and
  Lombok brownfield guardrails.
- [Errors And Resource Safety](reference/errors-and-resource-safety.md) — Checked vs.
  unchecked domain exceptions, preserving `InterruptedException` status, causal chaining,
  sealed `Result` ADTs, `try-with-resources`, `Path`/`Files` + explicit `UTF_8`, atomic
  moves, and closing `Files.walk`/`Files.lines` streams.
- [Concurrency And Logging Idioms](reference/concurrency-and-logging-idioms.md) —
  `ScopedValue` (`JEP 506`) vs. `ThreadLocal` on virtual threads, `CompletableFuture`
  executor traps, `ConcurrentHashMap` atomic compute hazards, `synchronized` vs.
  `ReentrantLock` (`JEP 491` threshold), SLF4J 2.x fluent logging, and PII hygiene.
- [Javadoc And Comments](reference/javadoc-and-comments.md) — JEP 467 Markdown Javadoc
  (`///`) on Java 23/25+ vs. classic `/** ... */` brownfield conventions, DocLint hygiene,
  when-to-comment decision rubric, refactoring litmus test, and `TODO` format.
- [Testing Best Practices](reference/testing-best-practices.md) — Code-level JUnit 5/6 +
  AssertJ craft: AAA structure, AssertJ fluent/recursive assertions, narrow exception
  checks, verified fakes over Mockito sprawl, `@ParameterizedTest`, `@Nested`, and
  deterministic async/time checks.
- [Anti-LLM-Slop Patterns](reference/anti-llm-slop-patterns.md) — Contrastive catalog of
  14 recurring LLM Java failure modes to reject during authoring and code review.
