# Enterprise Packaging And Maven Central

Package Enterprise JVM Kotlin services for reproducible container execution and publish
libraries with clean metadata, ABI guarantees, and Sonatype Central Portal compliance.

## Runnable Services And CLIs

- **Ktor 3 services and Clikt 5 CLIs:**
  - Use Gradle's `application` plugin (`./gradlew installDist`) when building layered
    Docker images so dependencies sit in a stable `lib/` layer separate from the thin
    application JAR (far better Docker layer caching than a single monolithic fat JAR).
  - Use the Shadow plugin (`com.gradleup.shadow`) or Ktor's `buildFatJar` task when a
    single executable JAR is required, ensuring `mergeServiceFiles()` is enabled so
    `META-INF/services/` providers (Exposed dialects, SLF4J, Flyway, Jackson/Ktor
    engines) are never overwritten.
- **Spring Boot 4 services:**
  - Use `bootJar` with layered extraction (`java -Djarmode=tools -jar app.jar extract --layers --launcher`)
    in multi-stage Docker builds, or Spring Boot's OCI image support when configured.
- **GraalVM Native Image:**
  - Viable for Clikt 5 CLIs and fast-startup Ktor/Spring Boot AOT services. Prefer
    `kotlinx.serialization` over reflection-heavy mappers, register JNI/resource metadata
    explicitly, and run the native test suite (`./gradlew nativeTest`) whenever native
    packaging is enabled.

## Publishable JVM Libraries And Maven Central Portal

- **Canonical Gradle publishing plugin:** Default to
  `com.vanniktech.maven.publish` (`0.37+`, supporting Gradle 9+ and JDK 17+) for Kotlin
  JVM libraries targeting Maven Central Portal (`central.sonatype.com`; legacy OSSRH
  endpoints are sunset):

```kotlin
plugins {
    id("com.vanniktech.maven.publish")
}

mavenPublishing {
    publishToMavenCentral()
    signAllPublications()
    coordinates("com.example", "my-kotlin-lib", version.toString())
    pom {
        name.set("My Kotlin Library")
        description.set("Short description")
        url.set("https://github.com/example/my-kotlin-lib")
        licenses { /* Apache-2.0 / MIT */ }
        developers { /* ... */ }
        scm { /* ... */ }
    }
}
```

- **Credentials and signing:** Supply Sonatype Central Portal tokens
  (`mavenCentralUsername`, `mavenCentralPassword`) and GPG signing properties
  (`signing.keyId`, `signing.password`, `signing.secretKeyRingFile` or
  `signing.inMemoryKey*`) through environment variables or CI secrets — never commit
  credentials or private keys to `gradle.properties`.
- **Publishing authorization boundary:** Run `./gradlew publishToMavenLocal` and verify
  clean consumer resolution freely during development, but never execute
  `./gradlew publishToMavenCentral` unless release publication is explicitly authorized.
- **Reproducible artifacts and metadata:** Enable `isPreserveFileTimestamps = false` and
  `isReproducibleFileOrder = true` on archive tasks, enable `kotlin { explicitApi() }`
  and `abiValidation`, include `sources` and Dokka/Javadoc JARs, and verify the published
  POM/Gradle Module Metadata in a clean consumer project before tagging a release.
