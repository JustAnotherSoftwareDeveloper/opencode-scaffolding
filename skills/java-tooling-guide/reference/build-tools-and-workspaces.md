# Build Tools And Workspaces

Always invoke the repository's committed wrapper (**`./mvnw`** or **`./gradlew`**) —
never assume the host's system `mvn` or `gradle` matches the project's required runtime
and plugin versions.

## Greenfield Default: Maven 3.9 LTS & Maven 4.0 Readiness

- **Commit the Maven Wrapper (`./mvnw`, `mvnw.cmd`, `.mvn/wrapper/`):** Pins the exact
  Maven distribution across local dev and CI. Use `mvnd` (Maven Daemon) locally when
  installed for faster iterative compiles while keeping `./mvnw` authoritative in CI.
- **Centralize versions in parent `<dependencyManagement>` & `<pluginManagement>`:** Pin
  every Maven plugin version explicitly (relying on default Super-POM plugin versions
  causes non-reproducible builds). Import framework BOMs (`spring-boot-dependencies`,
  `junit-bom`, `testcontainers-bom`) in `<dependencyManagement>` with `<type>pom</type>`
  and `<scope>import</scope>`.
- **Mandatory `maven-enforcer-plugin` guardrails:** Bind `enforce` to `validate` with:
  - `requireMavenVersion` (`[3.9.0,)`) and `requireJavaVersion` (matching target LTS)
  - `requireUpperBoundDeps` (catches silent older transitive overrides)
  - `banDuplicateClasses` (via `extra-enforcer-rules`, catches split packages and shadow
    JAR conflicts)
  - `bannedDependencies` (purges legacy `commons-logging`, `log4j:log4j`, `junit:junit`
    JUnit 4, or `javax.servlet`)
  - `reactorModuleConvergence` in multi-module builds
- **Multi-module reactor workflow:** Build targeted modules cleanly with
  `./mvnw test -pl :orders-domain -am` (`-am` builds upstream module dependencies) and run
  full verification from the reactor root with `./mvnw verify`. Keep `.mvn/jvm.config`
  checked into Git for JDK `--add-exports` flags required by Error Prone so builds work
  identically on every developer machine and CI runner.
- **Maven 4.0 readiness (Java 17+ to run):** Maven 4 introduces Model `4.1.0` and
  automatic **Build POM vs. Consumer POM** separation (stripping internal build plugins
  and test-only setup from published consumer metadata). Keep Maven 3.9 builds clean of
  deprecated expressions and use `flatten-maven-plugin` when CI-friendly `${revision}`
  versions are needed on Maven 3.9.

## First-Class Brownfield Parity: Gradle 9

Preserve Gradle in existing Gradle repositories and apply modern Gradle 9 standards (Java
17+ to run Gradle itself, Kotlin 2.x/Groovy 4 runtime):

- **Wrapper & Java Toolchains:** Always run `./gradlew` and declare
  `java { toolchain { languageVersion = JavaLanguageVersion.of(25) } }` so Gradle compiles
  and tests with the exact JDK independent of the daemon JVM.
- **Version Catalogs (`gradle/libs.versions.toml`):** Centralize all dependency versions,
  libraries, bundles, and plugins in `libs.versions.toml` rather than hardcoding version
  strings across subprojects.
- **`build-logic` included builds over `buildSrc`:** Share convention plugins across
  subprojects via `includeBuild("build-logic")` in `settings.gradle(.kts)` so editing a
  convention plugin does not invalidate every task cache globally.
- **Configuration Cache compatibility:** Gradle 9 designates Configuration Cache as the
  preferred execution mode (`org.gradle.configuration-cache=true`). Avoid capturing
  `Project` references inside task `doLast` actions or reading external files eagerly at
  configuration time.
- **Dependency verification:** Commit `gradle/verification-metadata.xml` (`./gradlew
  --write-verification-metadata sha256`) for high-security supply-chain checksum locking.
