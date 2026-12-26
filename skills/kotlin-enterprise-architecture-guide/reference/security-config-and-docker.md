# Security, Config, And Docker

Validate configuration at startup, enforce defense-in-depth at every HTTP/data boundary,
and package Enterprise JVM Kotlin services in minimal, non-root, multi-stage containers.

## Fail-Fast Typed Configuration

- **Never scatter `System.getenv(...)` calls across business code.** Bind environment
  variables and config files once at startup into immutable, validated configuration
  `data class`es:
  - Ktor 3: HOCON/YAML `application.yaml` bound into typed config classes (or Hoplite)
    with explicit `init { require(...) }` validation so missing secrets or invalid URLs
    abort startup immediately.
  - Spring Boot 4: `@ConfigurationProperties` + `@Validated` immutable Kotlin classes
    (`@ConfigurationPropertiesScan`).
- Keep secrets out of checked-in config files, Docker image layers, and startup logs.

## Authentication, Authorization, And OWASP JVM Defenses

- **Stateless OAuth2 / OIDC JWT auth:** Verify token signatures against JWKS, enforce
  strict `iss`, `aud`, `exp`, and `nbf` claims, and validate explicit tenant/resource
  ownership in domain services (object-level authorization — never rely on route auth
  alone).
- **Zero SQL/query injection:** Always use Exposed typed DSL expressions, parameterized
  Hibernate/jOOQ bindings, or `PreparedStatement` placeholders — never interpolate user
  input into raw SQL strings.
- **Serialization and XML safety:** Prefer `kotlinx.serialization` or strictly configured
  Jackson 3 (default typing disabled). Ban Java native `ObjectInputStream` deserialization
  on untrusted bytes, disable external entities (XXE) on any XML parser, normalize and
  verify target prefixes against Zip-Slip/path traversal, validate outbound URLs against
  SSRF internal IP ranges, and compare secrets/HMACs in constant time
  (`MessageDigest.isEqual`).

## Multi-Stage `eclipse-temurin` Dockerfiles

Build reproducible, cache-friendly, non-root runtime images:

```dockerfile
# Stage 1: build with committed Gradle wrapper
FROM eclipse-temurin:25-jdk AS build
WORKDIR /src
COPY gradlew settings.gradle.kts build.gradle.kts ./
COPY gradle gradle
COPY build-logic build-logic
RUN ./gradlew --no-daemon dependencies
COPY src src
RUN ./gradlew --no-daemon installDist

# Stage 2: minimal non-root JRE runtime
FROM eclipse-temurin:25-jre
RUN useradd --system --uid 10001 --create-home appuser
WORKDIR /app
COPY --from=build /src/build/install/app/lib ./lib
COPY --from=build /src/build/install/app/bin ./bin
USER 10001
EXPOSE 8080
ENV JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=70.0 -XX:+ExitOnOutOfMemoryError"
ENTRYPOINT ["./bin/app"]
```

- Copy `lib/` before thin application classes (or extract Spring Boot layers via
  `-Djarmode=tools -jar app.jar extract --layers --launcher`) so code-only rebuilds
  reuse cached dependency layers.
- Run as a non-root UID, include a clean `.dockerignore` (excluding `.git`, `.gradle`,
  `build/`, local secrets), and keep `--no-daemon` in Docker build steps.
