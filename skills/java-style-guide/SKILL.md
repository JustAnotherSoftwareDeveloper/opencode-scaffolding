---
name: java-style-guide
description: "Use as passive guidance for enterprise Java source-code craft: base style canon (Google/Palantir, Effective Java, OpenJDK), package visibility, Data-Oriented Programming records and sealed types, JSpecify 1.0 nullability, API and class design, collections and Streams/Gatherers, primitive/String/stdlib traps, resource safety, concurrency and SLF4J idioms, Markdown Javadoc, JUnit/AssertJ craft, and anti-LLM-slop patterns."
selection:
  role: reference
  tags:
    actions: [write Java code, review Java code, refactor Java code]
    inputs: [Java source file, Java unit test, code review target]
    outputs: [enterprise Java source style guidance]
    topics: [Java style, Google Java Style, Effective Java, records, sealed interfaces, JSpecify, NullAway, Streams, Javadoc, AssertJ, anti-slop]
    environments: [Java 25, Java 21, Java 17, JVM application, JVM library]
    constraints: [passive reference, Java-only scope, preserve existing repo conventions]
  use_when:
    - "writing, refactoring, or reviewing Java source files or unit tests at the code level"
  not_for:
    - "configuring Maven, Gradle, Spotless, Error Prone, CI, or library builds (use java-tooling-guide)"
    - "high-level Spring Boot, Hibernate, CLI, runtime, or Docker architecture (use java-architecture-guide)"
    - "high-level test layers, Spring TestContext caching, Testcontainers, or JaCoCo setup (use java-testing-guide)"
    - "Kotlin or Android code style (use kotlin-style-guide), or Scala/Groovy application authoring"
  supports: [enterprise-java-writer]
class: documentation
---

# Enterprise Java Style Guide

Passive code-level reference for writing maintainable, null-safe, binary-compatible Java
source code and unit tests targeting **Java 25 LTS** (greenfield default) and **Java
17/21 LTS** brownfield estates.

## Base Canon And Deltas

Key off three established Java authorities rather than restating basic Java syntax:

- **Google Java Style Guide + Palantir Delta:** Follow Google Java Style for naming,
  file layout, modifier ordering, UTF-8 encoding, and text-block delimiters, with two
  explicit deltas:
  - Default greenfield formatting to **Palantir Java Style** (120-char lines, 4-space
    indent, compact fluent/lambda wrapping); preserve `google-java-format` (100-char,
    2-space) in brownfield repos already configured for it.
  - Omit `default:` on exhaustive `switch` expressions over `sealed` types and `enum`s so
    `javac` flags missing cases when a new variant is added.
- **Joshua Bloch's *Effective Java* (3rd Ed.) + Java 17–25 Delta:** Preserve its design
  principles (static factories, builders, defensive copying, PECS, exceptions, binary
  compatibility, avoiding `Serializable`), while replacing pre-Java-17 boilerplate with
  modern language features: `record`s for value carriers, `sealed` hierarchies and pattern
  `switch` over visitor hierarchies, `List.of`/`List.copyOf` over manual unmodifiable
  ceremony, unnamed `_` over dummy variables, and virtual threads + `ScopedValue` over
  blocking-I/O thread-pool workarounds.
- **OpenJDK Project Amber & Loom Guidelines:** Apply Stuart Marks's `var` Style
  Guidelines, Brian Goetz's Data-Oriented Programming principles, and Java 23–25 Markdown
  Javadoc (`///`), `JEP 491`, and `JEP 506` semantics.

## Tool-Enforced vs. Prose-Guided Boundary

Delegate mechanical formatting, unused-import removal, annotation spacing, null checking,
and mechanical pattern rewrites to automated tooling configured in
`java-tooling-guide -> reference/formatting-and-static-analysis.md` and
`java-tooling-guide -> reference/compiler-and-null-safety.md` (Spotless + Palantir Java
Format, `javac -Xlint:all -Werror`, Error Prone, NullAway, Picnic `error-prone-support`
Refaster rules, and non-formatting Checkstyle). This guide covers design judgment,
modern Java idioms, and subtle stdlib or JVM traps that linters cannot infer alone.

## Conflict Precedence

When conventions disagree inside a target repository, resolve in this order:

- **Public binary and source API contracts (JLS Ch. 13):** Preserve existing public method
  signatures, serialized JSON/wire fields, package names, and binary linkage before
  applying stylistic preferences.
- **Repository toolchain configuration:** Follow the project's configured `javac` flags,
  Spotless formatter, Error Prone/NullAway/Picnic rules, and Checkstyle rules before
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
  Programming (`record`s with defensive compact/canonical constructors, `sealed interface`
  ADTs, exhaustive `switch` expressions with `case null` and `when` dominance), `enum`
  design, `Optional` return-only rules, `BigDecimal` money, `java.time` + `Clock`, and
  Jackson 3 vs. 2 / Jakarta Bean Validation edge DTOs.
- [Generics, Nullability, And Types](reference/generics-nullability-and-types.md) —
  JSpecify 1.0 (`@NullMarked`, `@Nullable`, `@NullUnmarked`) type-use syntax, NullAway
  ergonomics, Stuart Marks's `var` guidelines, PECS variance, zero raw types, pattern
  matching + unnamed variables (`_`), and `@Override`.
- [API And Class Design](reference/api-and-class-design.md) — Composition over
  inheritance, fragile-base-class discipline, two-way defensive copying, constructors/
  builders/`JEP 513`, signature and overloading hazards, `static` nested classes,
  `equals`/`hashCode`/`Comparable`/`Comparator` contracts, JLS Ch. 13 binary
  compatibility, `Serializable` avoidance, reflection/annotations hygiene, and Lombok
  brownfield guardrails.
- [Collections And Streams](reference/collections-and-streams.md) — Unmodifiable factory
  null/duplicate rules, view vs. snapshot semantics, `.toList()` vs. `Collectors`,
  defensive `Collectors.toMap`, Sequenced Collections, Stream Gatherers (`JEP 485`),
  functional interface and lambda craft, loops vs. Streams, and modern collection choices.
- [Primitives, Strings, And Stdlib Traps](reference/primitives-strings-and-stdlib-traps.md) —
  Wrapper caching and unboxing NPEs, `Math.abs(MIN_VALUE)` and exact arithmetic,
  floating-point comparison, precompiled `Pattern`, `String.split(regex, -1)`,
  `Locale.ROOT` (Turkish-I bug), `StringBuilder` vs. `+`, UTF-16 vs. Unicode code points,
  `URI` over `URL`, and `RandomGenerator`/`SecureRandom`.
- [Errors And Resource Safety](reference/errors-and-resource-safety.md) — Checked vs.
  unchecked domain exceptions, preserving `InterruptedException` status, causal chaining,
  sealed `Result` ADTs, `finally` masking, `try-with-resources`, `Path`/`Files` + explicit
  `UTF_8`, `ClassLoader.getResourceAsStream`, bounded stream reads, atomic moves, and
  closing `Files.walk`/`Files.lines` streams.
- [Concurrency And Logging Idioms](reference/concurrency-and-logging-idioms.md) —
  Safe publication (`final`/`volatile`), `ScopedValue` (`JEP 506`) vs. `ThreadLocal` on
  virtual threads, `ExecutorService` shutdown and `Future` exception hygiene,
  `CompletableFuture` executor traps, `ConcurrentHashMap` atomic compute hazards,
  `synchronized` vs. `ReentrantLock` (`JEP 491`), SLF4J 2.x fluent logging, and PII
  hygiene.
- [Javadoc And Comments](reference/javadoc-and-comments.md) — JEP 467 Markdown Javadoc
  (`///`) on Java 23/25+ vs. classic `/** ... */` brownfield conventions, DocLint hygiene,
  when-to-comment decision rubric, refactoring litmus test, and `TODO` format.
- [Testing Best Practices](reference/testing-best-practices.md) — Code-level JUnit 5/6 +
  AssertJ craft: AAA structure, AssertJ fluent/recursive assertions, narrow exception
  checks, verified fakes over Mockito sprawl, `@ParameterizedTest`, `@Nested`, and
  deterministic async/time checks.
- [Anti-LLM-Slop Patterns](reference/anti-llm-slop-patterns.md) — Contrastive catalog of
  20 recurring LLM Java failure modes to reject during authoring and code review.
