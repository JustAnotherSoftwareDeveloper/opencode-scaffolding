# Builds And Packaging

Package JVM libraries with clean transitive graphs, reproducible archives, and explicit
JPMS module identity; package services and CLIs with layered JARs, `jlink`, or GraalVM
Native Images matched to their deployment model.

## Publishable JVM Library Artifacts

Every reusable JAR published to Maven Central Portal or an internal registry must ship:

- **Main JAR, `-sources.jar`, and `-javadoc.jar`:** Required by Maven Central and vital
  for IDE ergonomics (`maven-source-plugin` + `maven-javadoc-plugin` with DocLint active).
- **Reproducible builds:** Set `<project.build.outputTimestamp>` in Maven (or
  `isPreserveFileTimestamps = false` / `isReproducibleFileOrder = true` in Gradle) so
  identical source commits produce byte-identical JAR checksums.
- **Explicit JPMS module identity:** Always declare `Automatic-Module-Name` in
  `MANIFEST.MF` (matching your reverse-DNS root package, e.g., `com.acme.billing`) via
  `maven-jar-plugin`, or provide a full `module-info.java` when the library's entire
  dependency graph is modularized. Never ship split packages across artifacts.
- **Clean Consumer POM / Gradle Module Metadata:**
  - On **Maven 4**, Consumer POMs are generated automatically (stripping build-only
    plugins/profiles). On **Maven 3.9**, use `flatten-maven-plugin` (`resolveCiFriendliesOnly`
    or `oss`) if you use `${revision}` placeholders or want stripped consumer POMs.
  - On **Gradle**, keep Gradle Module Metadata (`.module`) published alongside the POM so
    Gradle consumers retain `api` vs. `implementation` and variant attributes.
- **Multi-Release JARs (`META-INF/versions/<N>`):** Use only when a library must support
  an older baseline (e.g., Java 17) while opportunistically leveraging Java 21/25 APIs
  (`ScopedValue`, `KDF`), setting `Multi-Release: true` in `MANIFEST.MF`.
- **Shaded JAR warning:** Avoid fat/shaded libraries unless truly required; when shading
  an internal dependency with `maven-shade-plugin`, **always `<relocate>`** its package
  under your own namespace (e.g., `com.acme.lib.shaded.*`) and minimize JARs so you never
  poison downstream consumers' classpaths with conflicting versions.
- **Library BOMs:** When publishing 3+ coordinated modules, publish a dedicated `*-bom`
  artifact (`<packaging>pom</packaging>`) declaring every module version in
  `<dependencyManagement>`.

## Application Packaging (Layered JARs, `jlink`, And Native Image)

- **Spring Boot Layered JARs (default for containers):** Package with
  `spring-boot-maven-plugin` (`repackage`) and extract layers during Docker build via
  `java -Djarmode=tools -jar target/*.jar extract --layers --launcher --destination
  extracted` (Spring Boot 3.3+/4.0; replaces deprecated `-Djarmode=layertools`). Configure
  an explicit `<classifier>exec</classifier>` (producing `target/*-exec.jar`) only when
  another Maven module also consumes the plain non-repackaged JAR as a dependency.
- **`jlink` custom runtime images:** For minimal container footprint or self-contained
  JVM CLI archives without GraalVM closed-world limits, inspect required JDK modules with
  `jdeps --print-module-deps --ignore-missing-deps` and build a trimmed JRE via `jlink
  --strip-debug --no-man-pages --no-header-files --compress=zip-6`.
- **GraalVM Native Image:** Reserve for CLIs and scale-to-zero workloads requiring <50 ms
  startup (`native-maven-plugin` with `--no-fallback`, `picocli-codegen`, and audited
  `META-INF/native-image/` configs). Prefer standard JVM + Project Leyden AOT Cache
  (`-XX:AOTCache`) for long-running web services needing peak C2 JIT throughput.
