# Library Selection And Dependencies

Every dependency adds bytecode, transitive CVEs, classloader surface, and upgrade drag.
Prefer modern Java 21/25 stdlib capabilities first, align all framework transitive graphs
through BOMs, and enforce strict compile vs. runtime scope hygiene.

## Modern JDK 21/25 Stdlib-First Rubric

Before adding a utility dependency, verify whether Java 21/25 already solves it cleanly:

- **Skip Lombok in greenfield:** `record`s, sealed interfaces, pattern matching, and
  compact constructors eliminate DTO boilerplate without fighting Error Prone/NullAway or
  breaking JPA entities.
- **Skip Guava / Apache Commons for basics:** Use `List.of`/`Map.of`/`List.copyOf`,
  `String.isBlank`/`formatted`/`strip`, `Objects.requireNonNull`, `Files.readString`/
  `writeString`, `java.net.http.HttpClient`, `java.time`, `SequencedCollection`, and
  `Stream.gather` instead of pulling multi-MB utility libraries for one helper method.
  Keep Guava/Commons only when using specialized data structures (`Table`, `RangeMap`,
  `Graph`) or complex codecs/CSV/archive utilities genuinely absent from the JDK.
- **Skip legacy HTTP/JSON/Date libraries:** Use Spring `RestClient` or JDK `HttpClient`
  (not `RestTemplate` or legacy Apache HttpClient 4), Jackson 3 (`tools.jackson`) or
  Jackson 2 matching the framework line, and `java.time` (not Joda-Time).

## Scope And Transitive Hygiene

- **Maven scopes:**
  - `compile` (default): Public API and implementation dependencies needed at compile and
    runtime.
  - `runtime`: JDBC drivers (`postgresql`), SLF4J implementations (`logback-classic`), and
    SPI providers that application code should never import directly.
  - `provided`: Container-supplied APIs (e.g., `jakarta.servlet-api` in WAR deployments)
    or compile-only annotations that consumers do not need at runtime. Note: keep
    `org.jspecify:jspecify` at `compile` scope on libraries so consumers and NullAway see
    nullability annotations on the compile classpath (`CLASS` retention, ~4 KB, zero
    transitive deps).
  - `test`: JUnit 6, AssertJ, Mockito, Testcontainers, WireMock, ArchUnit, `datasource-proxy`.
- **Gradle configurations (brownfield parity):** Default to `implementation` (hides
  transitive internals from consumers' compile classpaths); expose `api` (`java-library`
  plugin) **only** for types appearing in public method signatures or supertypes. Run the
  Autonomous Apps `dependency-analysis` plugin to catch unused or mis-scoped dependencies.
- **BOM alignment:** Import official BOMs (`spring-boot-dependencies`, `jackson-bom`,
  `junit-bom`, `testcontainers-bom`) and omit individual child versions so coordinated
  modules upgrade atomically without `NoSuchMethodError` version skew.

## Supply-Chain Security And Auditing

- **Prevent version drift and classpath poisoning:** Enforce `requireUpperBoundDeps` and
  `banDuplicateClasses` in Maven Enforcer (or Gradle `failOnVersionConflict()` /
  `verification-metadata.xml`), and purge legacy logging implementations (`commons-logging`,
  `log4j:log4j`) before adding SLF4J bridges.
- **Generate SBOMs and scan CVEs in CI:** Produce a CycloneDX SBOM via
  `cyclonedx-maven-plugin` (`./mvnw cyclonedx:makeAggregateBom`) and scan artifacts/images
  in CI with **Trivy** or **OWASP Dependency-Check** (configured against NVD API keys or
  Grype/OSV databases).
- **Never commit credentials in `pom.xml` or `settings.xml`:** Keep private repository
  tokens strictly in CI secrets / `~/.m2/settings.xml` referencing `${env.REPO_TOKEN}`.
