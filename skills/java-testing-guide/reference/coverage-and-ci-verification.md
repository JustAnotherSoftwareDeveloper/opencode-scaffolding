# Coverage And CI Verification

Measure **branch and line coverage** accurately across unit (`*Test`) and integration
(`*IT`) suites without falling into Maven's `@{argLine}` or multi-module aggregation
traps.

## Multi-Module Maven JaCoCo Architecture

Two classic Maven JaCoCo bugs silently produce empty or 0% coverage reports:

1. **Clobbered `argLine`:** Writing `<argLine>${surefireArgLine} -javaagent:...</argLine>`
   evaluates `${surefireArgLine}` *before* JaCoCo sets it, dropping the JaCoCo agent.
   Always use Maven's **late evaluation syntax `@{...}`** (and declare empty default
   properties `<surefireArgLine></surefireArgLine>` / `<failsafeArgLine></failsafeArgLine>`
   in `<properties>`).
2. **`report-aggregate` in the root parent POM:** Running `report-aggregate` in the root
   POM executes *before* child modules run tests, yielding an empty report. Always create
   a **dedicated `coverage-report` submodule listed last in `<modules>`** that depends on
   every measured module.

Blueprint for root parent `<pluginManagement>`:

```xml
<plugin>
  <groupId>org.jacoco</groupId>
  <artifactId>jacoco-maven-plugin</artifactId>
  <version>${jacoco.version}</version>
  <executions>
    <execution>
      <id>prepare-agent</id>
      <goals><goal>prepare-agent</goal></goals>
      <configuration>
        <destFile>${project.build.directory}/jacoco.exec</destFile>
        <propertyName>surefireArgLine</propertyName>
      </configuration>
    </execution>
    <execution>
      <id>prepare-agent-integration</id>
      <goals><goal>prepare-agent-integration</goal></goals>
      <configuration>
        <destFile>${project.build.directory}/jacoco-it.exec</destFile>
        <propertyName>failsafeArgLine</propertyName>
      </configuration>
    </execution>
  </executions>
</plugin>
```

Wire Surefire with `<argLine>@{surefireArgLine} -javaagent:...</argLine>`, wire Failsafe
with `<argLine>@{failsafeArgLine} -javaagent:...</argLine>`, and configure the final
`coverage-report` module's `report-aggregate` execution at phase `verify` to consume both
`**/jacoco.exec` and `**/jacoco-it.exec`.

- **Enforce branch coverage, not line coverage alone:** Add a `jacoco:check` rule on both
  `LINE` and `BRANCH` counters (ratcheting thresholds upward in brownfield repos instead
  of setting fake 100% gates that encourage assertion-free tests).
- **Gradle 9 parity:** Apply the built-in `jacoco-report-aggregation` plugin in a
  dedicated aggregator subproject paired with `jvm-test-suite`.

## Denominator And Exclusion Hygiene

Exclude only genuinely untestable generated or bootstrap code — never exclude domain
services to game coverage percentages:

- Exclude generated sources (`target/generated-sources/**`, MapStruct/jOOQ/Protobuf
  generated packages) and trivial `Application.main()` entrypoints.
- In brownfield Lombok repos, set `lombok.addLombokGeneratedAnnotation = true` in
  `lombok.config` (JaCoCo automatically ignores methods annotated `@Generated`).
- Keep `record` compact constructors and domain invariants covered — do not blanket-
  exclude all DTO/model packages if they contain validation logic.

## CI Execution Split, JFR Diagnostics, And JDK Matrices

- **Fast PR gate (seconds–2 min):** `./mvnw -B spotless:check test` (formatting, Enforcer,
  `javac -Werror`, Error Prone + NullAway, `*Test` unit suite, ArchUnit).
- **Full verification gate (Docker-enabled CI):** `./mvnw -B verify` (Failsafe `*IT` with
  singleton Testcontainers 2.0, WireMock 3, Flyway + Hibernate validation, JaCoCo
  `report-aggregate` + `check`, plus unit-scoped PITest on changed modules).
- **Slow-test profiling:** Enable JUnit 6's built-in **JFR launcher listener** (or inspect
  Surefire/Failsafe XML timings) to catch Spring TestContext cache misses or container
  restarts before CI drifts into multi-minute regressions.
- **JDK LTS matrix:** Run application CI on the target production LTS (**Java 25**), and
  run publishable JVM library CI across a matrix of the declared minimum baseline (e.g.,
  **Java 17 or 21**) plus **Java 25 LTS**.
