# CI And Publishing

Verify Java artifacts across all build, test, and clean-consumer layers in CI, and
publish open-source JVM libraries to the **Maven Central Portal** (`central.sonatype.com`)
— never legacy sunset OSSRH.

## Four-Layer Verification Ladder Before Release

1. **Static & fast unit gate:** `./mvnw spotless:check test` (validates formatting,
   `maven-enforcer-plugin`, `javac -Xlint:all -Werror`, Error Prone + NullAway, `*Test`
   unit suite, and ArchUnit).
2. **Full verification & coverage gate:** `./mvnw verify` (runs Failsafe `*IT` integration
   tests with Testcontainers 2.0, JaCoCo `check`/`report-aggregate`, and Javadoc DocLint).
3. **Archive & metadata inspection:** Inspect the built JAR (`jar tf target/*.jar`),
   verify `MANIFEST.MF` (`Automatic-Module-Name`, version), confirm `-sources.jar` and
   `-javadoc.jar` exist, and inspect the generated Consumer POM (`target/flattened-pom.xml`
   or Maven 4 consumer POM) for leaked `test`/`provided` dependencies or unresolved
   `${revision}` variables.
4. **Clean consumer smoke test (libraries):** Install into an isolated local Maven repo
   (`./mvnw install -Dmaven.repo.local=/tmp/m2-verify`) and compile + run a minimal
   separate consumer project outside the reactor against the published coordinates. This
   proves transitive dependency resolution, JSpecify annotations, and JPMS module naming
   work outside the source tree.

## GitHub Actions CI Blueprint

- Pin actions by full commit SHA or major release tags; use `actions/setup-java@v4` with
  `distribution: 'temurin'`, `java-version: '25'` (plus a `'21'` matrix leg for libraries
  supporting Java 21 LTS), and `cache: 'maven'` (or `gradle/actions/setup-gradle` for
  Gradle repos).
- Always run the committed wrapper (`./mvnw -B ...` batch mode, or `./gradlew --no-daemon`).
- Split fast PR feedback (format + compile + Error Prone/NullAway + unit `*Test` +
  ArchUnit) from heavier Docker-backed `*IT`, JaCoCo aggregation, SBOM (`cyclonedx`),
  Trivy/CVE scanning, and unit-scoped PITest checks.

## Maven Central Portal Publishing (OSSRH Sunset)

Sonatype permanently **sunset OSSRH (`oss.sonatype.org` / Nexus v2) on June 30, 2025**.
Reject any legacy `nexus-staging-maven-plugin` or `oss.sonatype.org` URLs in new or
updated pipelines:

- **Target endpoint:** **Maven Central Portal** (`https://central.sonatype.com/api/v1/publisher`)
  with verified namespace ownership (`io.github.<user>` or custom DNS domain) and Portal
  User Tokens (never legacy OSSRH passwords).
- **Maven default — `central-publishing-maven-plugin`:**
  ```xml
  <plugin>
    <groupId>org.sonatype.central</groupId>
    <artifactId>central-publishing-maven-plugin</artifactId>
    <version>${central-publishing.version}</version>
    <extensions>true</extensions>
    <configuration>
      <publishingServerId>central</publishingServerId>
      <autoPublish>false</autoPublish>
    </configuration>
  </plugin>
  ```
  Pair with `maven-gpg-plugin` (PGP signing required by Maven Central), `maven-source-plugin`,
  and `maven-javadoc-plugin` inside a `-Prelease` profile.
- **Cross-tool & CLI releases — JReleaser:** Ideal for both Gradle libraries targeting
  Maven Central Portal (stage locally, let JReleaser sign + upload/publish via Portal API)
  and Picocli/GraalVM CLI distributions (GitHub Releases, Homebrew, SDKMAN!, Scoop,
  checksums, and Sigstore/PGP signing).
- **Release authorization:** Never run external publishing or deployment commands without
  explicit user authorization; prefer short-lived OIDC tokens and protected release
  environments over long-lived static secrets whenever supported by the target registry.
