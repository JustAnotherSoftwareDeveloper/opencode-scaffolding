# Enterprise Maven And Plugins

Greenfield Enterprise JVM Kotlin projects default to **Gradle 9+ Kotlin DSL**, but many
enterprise JVM organizations run existing **Maven (`./mvnw`)** reactors. Preserve Maven
in brownfield repos and wire Kotlin compiler plugins accurately in both build tools.

## Essential Kotlin JVM Compiler Plugins

Framework reflection and serialization in Enterprise JVM Kotlin require compiler plugins
rather than hand-cranked `open` classes or reflection hacks:

- **`kotlin-spring` (wraps `all-open`):** Automatically opens classes and members
  annotated with Spring stereotypes (`@Component`, `@Service`, `@Repository`,
  `@Configuration`, `@Transactional`, `@Async`, `@Cacheable`) so CGLIB proxies work
  without manual `open` modifiers everywhere.
- **`kotlin-jpa` (wraps `no-arg` + `all-open` for JPA):** Generates synthetic zero-arg
  constructors callable via reflection (invisible to Kotlin callers, preserving non-null
  invariants) and opens `@Entity`, `@Embeddable`, and `@MappedSuperclass` classes for
  Hibernate lazy proxies. Never rely on `kotlin-jpa` alone to make a `data class` safe as
  a JPA `@Entity` — always use regular `class` entities.
- **`kotlin-serialization`:** Generates compile-time `KSerializer` implementations for
  `@Serializable` types (required for Ktor 3 `kotlinx.serialization` and fast zero-reflection
  DTOs).
- **`kotlin-sam-with-receiver`:** Optional convenience when integrating with Java DSLs
  that expect SAM receivers.

In Gradle 9+ Kotlin DSL, declare these via the version catalog (`alias(libs.plugins.kotlin.jpa)`,
`alias(libs.plugins.kotlin.spring)`, `alias(libs.plugins.kotlin.serialization)`).

## Brownfield Maven (`./mvnw`) Parity

When editing an existing Maven Kotlin repository:

- **Invoke `./mvnw` exclusively** and keep `kotlin-maven-plugin` version aligned with
  `kotlin-stdlib` and `kotlin-reflect` via `<properties>` or `kotlin-bom`.
- **Mixed Java + Kotlin compile order:** Configure `kotlin-maven-plugin` executions
  (`compile`, `test-compile`) BEFORE `maven-compiler-plugin`, and bind
  `maven-compiler-plugin`'s `default-compile` and `default-testCompile` to `none` with
  explicit post-Kotlin `java-compile` and `java-test-compile` executions. Without this
  ordering, Java classes cannot reference Kotlin classes compiled in the same module:

```xml
<plugin>
  <groupId>org.apache.maven.plugins</groupId>
  <artifactId>maven-compiler-plugin</artifactId>
  <executions>
    <execution><id>default-compile</id><phase>none</phase></execution>
    <execution><id>default-testCompile</id><phase>none</phase></execution>
    <execution><id>java-compile</id><phase>compile</phase><goals><goal>compile</goal></goals></execution>
    <execution><id>java-test-compile</id><phase>test-compile</phase><goals><goal>testCompile</goal></goals></execution>
  </executions>
</plugin>
```
- **Compiler plugin wiring in `kotlin-maven-plugin`:** Add `<compilerPlugins>` (`spring`,
  `jpa`, `kotlinx-serialization`) inside `<configuration>` and add the matching
  `kotlin-maven-allopen`, `kotlin-maven-noarg`, or `kotlin-maven-serialization` artifacts
  inside the plugin's `<dependencies>` block.
- **Strict K2 flags in Maven:** Pass `-Xjsr305=strict`, `-Xjspecify-annotations=strict`,
  and `-Xconsistent-data-class-copy-visibility` inside `<args>` and set `<jvmTarget>`
  matching the project's `<maven.compiler.release>`.
- **Formatting and static analysis in Maven:** Use `spotless-maven-plugin` (with `ktfmt`
  or `ktlint`) and `detekt-maven-plugin` (or existing repo plugins) bound to `verify` so
  `./mvnw verify` enforces the same quality ladder as Gradle.
