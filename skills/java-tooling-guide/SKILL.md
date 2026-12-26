---
name: java-tooling-guide
description: "Use as passive guidance for enterprise Java tooling and delivery: Maven 3.9/4.0 and Gradle 9 builds, BOMs and stdlib-first dependency governance, javac with JSpecify/Error Prone/NullAway, Spotless and Palantir Java Format, Checkstyle and OpenRewrite, JAR/native packaging, CI, and Maven Central Portal publishing."
selection:
  role: reference
  tags:
    actions: [configure Maven, configure Gradle, manage Java dependencies, configure Java static analysis, package JVM library, publish to Maven Central]
    inputs: [pom.xml, build.gradle.kts, libs.versions.toml, dependency request, packaging request]
    outputs: [enterprise Java tooling and packaging guidance]
    topics: [Maven, Gradle 9, Error Prone, NullAway, JSpecify, Spotless, Checkstyle, OpenRewrite, Maven Central Portal, JReleaser, CI]
    environments: [Java application, Java service, Java CLI, JVM library]
    constraints: [passive reference, Java-only scope, preserve existing repo build tool unless migrating]
  use_when:
    - "configuring Maven, Gradle, javac, Error Prone, NullAway, Spotless, Checkstyle, OpenRewrite, CI, or library builds"
  not_for:
    - "code-level Java idioms, records, JSpecify syntax, or unit-test craft (use java-style-guide)"
    - "high-level Spring Boot, Hibernate, CLI, runtime, or Docker architecture (use java-architecture-guide)"
    - "high-level JUnit 6, Spring TestContext caching, Testcontainers, WireMock, or JaCoCo setup (use java-testing-guide)"
    - "Kotlin or Android build tooling (use kotlin-tooling-guide), or Scala/Groovy builds"
  supports: [enterprise-java-writer]
class: documentation
---

# Enterprise Java Tooling Guide

Passive reference for modern Java project tooling, dependency governance, compiler null
safety, formatting/static analysis, JAR and native builds, CI pipelines, and secure
artifact publishing — **Maven-first** (**Maven 3.9 LTS / Maven 4.0**) for greenfield
projects with first-class **Gradle 9** brownfield parity.

Preserve an existing repository's build tool (`./mvnw` vs. `./gradlew`), formatter, and
plugin pipeline unless migration is explicitly authorized. For greenfield projects,
default to **Maven Wrapper (`./mvnw`)**, **Java 25 LTS** (`<maven.compiler.release>25</maven.compiler.release>`),
**`maven-enforcer-plugin`**, **JSpecify 1.0 + Error Prone + NullAway**, and **Spotless +
Palantir Java Format**.

## Reference Files

- [Build Tools And Workspaces](reference/build-tools-and-workspaces.md) — Maven-first
  lifecycle (`./mvnw`, Maven 3.9 LTS & Maven 4.0 Build/Consumer POMs, multi-module
  reactor `-pl ... -am`, parent POM + BOMs, `maven-enforcer-plugin`, `.mvn/jvm.config`,
  `mvnd`) and Gradle 9 brownfield parity (`./gradlew`, `libs.versions.toml`, `build-logic`
  included builds, Configuration Cache, Java Toolchains, `verification-metadata.xml`).
- [Library Selection And Dependencies](reference/library-selection-and-dependencies.md) —
  Java 21/25 stdlib-first rubric (skipping unnecessary Lombok, Guava, Apache Commons,
  `RestTemplate`), BOM alignment, Maven scopes & Gradle `implementation`/`api`,
  convergence/duplicate-class enforcement, SLF4J exclusion hygiene, and SBOM/CVE audits.
- [Compiler And Null Safety](reference/compiler-and-null-safety.md) — Strict `javac`
  (`<release>`, `-Xlint:all`, `-Werror`, `-parameters`), JSpecify 1.0 + Error Prone +
  NullAway (`JSpecifyMode=true`, `OnlyNullMarked=true`, `.mvn/jvm.config` `--add-exports`),
  Picnic `error-prone-support` (`error-prone-contrib` + `refaster-runner` auto-patching),
  Gradle `net.ltgt.errorprone` / Palantir `gradle-baseline` parity, and incremental
  brownfield `@NullMarked` ratcheting.
- [Formatting And Static Analysis](reference/formatting-and-static-analysis.md) —
  Three-layer Ruff-equivalent Java quality pipeline: Spotless + Palantir Java Format
  (`ratchetFrom`, `google-java-format` brownfield variant), compile-time Error Prone +
  Picnic Refaster, non-formatting Checkstyle structural rules, curated PMD 7 (Java 25
  native) / SpotBugs + FindSecBugs / Semgrep, and OpenRewrite (`rewrite-static-analysis`
  + Picnic Refaster bridge) automated migrations.
- [Builds And Packaging](reference/builds-and-packaging.md) — Publishable library JARs
  (reproducible `outputTimestamp`, `Automatic-Module-Name`/`module-info.java`, multi-release
  JARs, `sources`/`javadoc` JARs, Maven 4 Consumer POM / `flatten-maven-plugin` / Gradle
  Module Metadata, BOMs, `maven-shade-plugin` relocation), Spring Boot layered JARs
  (`-Djarmode=tools`), `jlink`, and GraalVM Native Image.
- [CI And Publishing](reference/ci-and-publishing.md) — Multi-layer verification ladder,
  GitHub Actions CI (`actions/setup-java` caching), clean consumer resolution verification,
  Maven Central Portal (`central.sonatype.com`, replacing sunset OSSRH),
  `central-publishing-maven-plugin` & JReleaser, and GPG/OIDC release security.
