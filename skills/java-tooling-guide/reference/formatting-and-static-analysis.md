# Formatting And Static Analysis

Enforce zero-bikeshedding formatting mechanically via **Spotless + Palantir Java Format**,
reserve Checkstyle for structural rules that never conflict with the formatter, and use
**OpenRewrite** for deterministic ecosystem upgrades.

## Spotless + Palantir Java Format (Greenfield Default)

Default greenfield Java projects to **Spotless** (`spotless-maven-plugin` or
`com.diffplug.spotless` on Gradle) running **Palantir Java Format** (120-character lines,
4-space indentation, compact lambdas/chains, clean JSpecify type-use annotation spacing):

```xml
<plugin>
  <groupId>com.diffplug.spotless</groupId>
  <artifactId>spotless-maven-plugin</artifactId>
  <version>${spotless.version}</version>
  <configuration>
    <java>
      <palantirJavaFormat>
        <version>${palantir-java-format.version}</version>
      </palantirJavaFormat>
      <removeUnusedImports />
      <formatAnnotations />
      <trimTrailingWhitespace />
      <endWithNewline />
    </java>
  </configuration>
</plugin>
```

- **Workflow:** Run `./mvnw spotless:apply` locally and `./mvnw spotless:check` in CI
  (bound to `validate` or `verify`).
- **Brownfield `google-java-format` parity:** Preserve `google-java-format` (100-char
  lines, 2-space Google style or 4-space AOSP style) in repositories already standardized
  on it.
- **Brownfield ratcheting (`ratchetFrom`):** When adding Spotless to an unformatted legacy
  repository, configure `<ratchetFrom>origin/main</ratchetFrom>` so Spotless enforces
  formatting only on files modified relative to `main`, avoiding repository-wide reformat
  commits that obscure git blame.
- **Formatter JDK compatibility:** Keep Spotless and Palantir/Google formatter versions
  current so they parse Java 21–25 syntax (record patterns, unnamed `_`, `///` Markdown
  Javadoc) cleanly without corrupting `///` comment continuity.

## Checkstyle, SpotBugs, And PMD (Signal vs. Noise)

- **Checkstyle:** Never duplicate whitespace, indentation, or line-wrapping checks in
  Checkstyle when Spotless is active — they fight each other constantly. Restrict
  Checkstyle to semantic/structural rules the formatter cannot enforce:
  - `AvoidStarImport` (bans wildcard imports)
  - `IllegalImport` / `IllegalInstantiation` (bans `java.util.Date`, `sun.*`, `Optional`
    abuse)
  - `JavadocStyle` / `MissingJavadocType` on public library APIs
  - Naming conventions and `OneTopLevelClass`
- **Error Prone first, SpotBugs/PMD selectively:** Error Prone runs inside `javac` with
  minimal false positives and catches real bugs (`StringCaseLocaleUsage` for the Turkish-I
  bug, `FutureReturnValueIgnored`, `EqualsHashCode`, `MustBeClosedChecker`). Add
  **SpotBugs** (with FindSecBugs) or **PMD** only with a curated, low-noise ruleset —
  default all-rules PMD configurations generate high noise and encourage `@SuppressWarnings`
  fatigue.

## OpenRewrite Automated Upgrades

For mechanical codebase-wide upgrades (Java 8 → 17/21/25, `javax` → `jakarta`, JUnit 4 →
5/6, Spring Boot 3 → 4, Jackson 2 → 3), prefer **OpenRewrite** Lossless Semantic Tree
(LST) recipes over regex scripts or manual search-and-replace:

```bash
./mvnw -U org.openrewrite.maven:rewrite-maven-plugin:dryRun \
  -Drewrite.recipeArtifacts=org.openrewrite.recipe:rewrite-migrate-java \
  -Drewrite.activeRecipes=org.openrewrite.java.migrate.UpgradeToJava25
```

Always start with `dryRun`, inspect the generated patch (`target/rewrite/rewrite.patch`),
apply in a dedicated commit separate from feature changes, and re-run `./mvnw spotless:apply
verify`.
