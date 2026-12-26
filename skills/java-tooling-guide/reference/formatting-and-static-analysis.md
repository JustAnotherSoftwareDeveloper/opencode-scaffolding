# Formatting And Static Analysis

Java has no single all-in-one binary like Ruff or Biome. Match their fast, auto-fixable
feedback loop with a **three-layer quality pipeline** ordered from cheapest to deepest:
deterministic formatting via **Spotless**, compile-time bug/idiom checking via **Error
Prone + NullAway + Picnic `error-prone-support`**, and targeted structural or security
gates via **Checkstyle**, **PMD 7**, **SpotBugs**, **Semgrep**, and **OpenRewrite**.

## Three-Layer Ruff-Equivalent Pipeline

Run the cheapest mechanical gates first and reserve deeper analysis for compilation and
CI verification:

- **Layer 1 — Deterministic Formatter (`ruff format` equivalent):** Spotless with
  **Palantir Java Format** (greenfield) or `google-java-format` (brownfield) handles
  whitespace, wrapping, unused-import removal, and annotation formatting in seconds.
- **Layer 2 — Compile-Time Linter & Auto-Fixer (`ruff check --fix` equivalent):**
  `javac -Xlint:all -Werror` + **Error Prone** + **NullAway** + **Picnic
  `error-prone-support`** (`error-prone-contrib` + `refaster-runner`) catches real bug
  patterns (`StringCaseLocaleUsage`, `FutureReturnValueIgnored`, `EqualsHashCode`,
  `MustBeClosedChecker`, null dereferences) and enforces idiomatic Stream/Optional/
  AssertJ/SLF4J rewrites during compilation (see
  [Compiler And Null Safety](compiler-and-null-safety.md)).
- **Layer 3 — Structural, Smell, & Security Gates:** Non-formatting **Checkstyle** for
  banned imports and Javadoc contracts, optional curated **PMD 7** (native Java 25
  grammar) or **SpotBugs + FindSecBugs** for bytecode security/concurrency defects, and
  **Semgrep** for fast PR-scoped Spring/Jakarta security checks.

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

## Checkstyle, PMD 7, SpotBugs, And Semgrep (Signal vs. Noise)

- **Checkstyle (strictly non-formatting):** Exclude whitespace, indentation, and
  line-wrapping rules from Checkstyle whenever Spotless is active so the two tools never
  fight. Restrict Checkstyle to structural and ban rules the formatter cannot enforce:
  - `AvoidStarImport` (bans wildcard imports)
  - `IllegalImport` / `IllegalInstantiation` (bans `java.util.Date`, `sun.*`, JUnit 4
    `org.junit.*` in JUnit 5/6 repos, and legacy `javax.annotation.*` in JSpecify repos)
  - `JavadocStyle` / `MissingJavadocType` on public library APIs
  - Naming conventions and `OneTopLevelClass`
- **PMD 7 (Java 25 native) & CPD:** PMD 7 parses modern Java 25 syntax natively and
  provides Copy/Paste Detection (CPD) with SARIF output. Enable only a curated, low-noise
  ruleset (error-prone, best-practices, multithreading) — default all-rules PMD configs
  create high noise and `@SuppressWarnings` fatigue.
- **SpotBugs + FindSecBugs:** Runs post-compile on bytecode (`.class` files) to detect
  concurrency hazards and entry-level security flaws (SQL/command injection, weak crypto,
  deserialization sinks) that source-only tools miss.
- **Semgrep (PR-scoped SAST):** Use Semgrep in CI (`semgrep scan`) when you want fast,
  diff-scoped security and Spring/Jakarta framework rules without full-repo build weight.

## OpenRewrite Automated Upgrades And `rewrite-static-analysis`

For mechanical codebase-wide upgrades (Java 8 → 17/21/25, `javax` → `jakarta`, JUnit 4 →
5/6, Spring Boot 3 → 4, Jackson 2 → 3) and fleet-wide static-analysis remediation, use
**OpenRewrite** Lossless Semantic Tree (LST) recipes instead of regex scripts:

```bash
./mvnw -U org.openrewrite.maven:rewrite-maven-plugin:dryRun \
  -Drewrite.recipeArtifacts=org.openrewrite.recipe:rewrite-migrate-java \
  -Drewrite.activeRecipes=org.openrewrite.java.migrate.UpgradeToJava25
```

- **Static analysis & Picnic Refaster bridge:** Combine
  `org.openrewrite.recipe:rewrite-static-analysis` with Picnic's Refaster recipes inside
  OpenRewrite to apply idiomatic cleanup across multi-module repositories in a single
  mechanical PR without hand-editing hundreds of files.
- **Safe rollout workflow:** Always start with `dryRun`, inspect `target/rewrite/rewrite.patch`,
  apply in a dedicated commit separate from feature work, and re-run
  `./mvnw spotless:apply verify`.
