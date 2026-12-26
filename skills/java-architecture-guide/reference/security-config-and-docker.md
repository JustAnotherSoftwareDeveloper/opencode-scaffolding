# Security, Config, And Docker

Validate configuration fail-fast at startup, harden JVM applications against OWASP Java
attack classes, and ship lean, non-root, container-aware layered Docker images.

## Fail-Fast Type-Safe Configuration

- **Use `@ConfigurationProperties` `record`s + `@Validated`:** Replace scattered `@Value`
  strings with immutable configuration records validated at startup via Jakarta Bean
  Validation (`@NotBlank`, `@Positive`, `@Valid`). Missing or malformed env vars fail
  startup immediately before serving traffic:
  ```java
  @Validated
  @ConfigurationProperties(prefix = "app.billing")
  public record BillingProperties(
      @NotBlank String gatewayUrl,
      @NotNull Duration timeout,
      @Positive int maxConcurrency) {}
  ```
- **Secrets hygiene:** Never commit secrets into `application.yml` or bake them into
  Docker layers. Inject secrets via runtime environment variables, Kubernetes mounted
  files (`spring.config.import=configtree:/run/secrets/`), or a secrets manager.

## Spring Security And OWASP Java Defenses

- **Explicit stateless `SecurityFilterChain`:** For REST APIs, configure
  `SessionCreationPolicy.STATELESS`, explicit `authorizeHttpRequests(...)` with
  `.anyRequest().authenticated()` deny-by-default, OAuth2/OIDC JWT Resource Server
  validation (issuer + audience + signature checks), tight CORS origins (never `*` with
  credentials), and method-level authorization (`@EnableMethodSecurity` + `@PreAuthorize`).
  Keep CSRF enabled for cookie/session-authenticated browser endpoints; disable CSRF only
  on stateless bearer-token APIs.
- **Ban Java native deserialization (`ObjectInputStream`):** Reject untrusted
  `ObjectInputStream` payloads (a recurring RCE gadget-chain vector). If a legacy protocol
  forces native deserialization, enforce a strict allowlist `ObjectInputFilter`.
- **SQL & JPQL injection:** Always use bound parameters (`:name` / `?1`) in JPA JPQL,
  Criteria API, jOOQ, and `PreparedStatement` — never concatenate user input into JPQL,
  native SQL, or dynamic `Sort.by(untrustedColumn)` expressions (validate sort columns
  against an explicit allowlist!).
- **XXE-hardened XML parsers:** Disable DTDs and external entities on
  `DocumentBuilderFactory`, `SAXParserFactory`, and `XMLInputFactory`
  (`XMLConstants.FEATURE_SECURE_PROCESSING`, `disallow-doctype-decl=true`).
- **Zip-Slip & path traversal:** Resolve user-supplied paths against a canonical base root
  and verify containment before I/O:
  ```java
  Path normalizedBase = baseDir.toAbsolutePath().normalize();
  Path resolved = normalizedBase.resolve(untrustedName).normalize();
  if (!resolved.startsWith(normalizedBase)) {
      throw new SecurityException("Path escapes target directory");
  }
  ```
- **SSRF, cryptography, and secrets comparison:** Validate outbound user-controlled URLs
  against scheme allowlists and resolved private/loopback/link-local/metadata IP ranges.
  Use `SecureRandom` (never `java.util.Random`) for tokens, `MessageDigest.isEqual` for
  constant-time HMAC/token verification, Argon2id (`Argon2PasswordEncoder`) for passwords,
  and Java 25's `javax.crypto.KDF` API (`JEP 510`) for HKDF/PBKDF2 key derivation.
- **JNDI / log injection:** Never pass untrusted input into JNDI `InitialContext.lookup()`
  or strip-free CRLF log headers; keep Log4j2/Logback patched and structured JSON enabled.

## Production Multi-Stage Dockerfiles (Java 25 LTS & Spring Boot 4)

Use multi-stage builds separating the JDK build/extraction stage from a minimal JRE (or
`jlink`/distroless) non-root runtime stage, extracting Spring Boot layered JARs with
`-Djarmode=tools` (replacing deprecated `-Djarmode=layertools`):

```dockerfile
# syntax=docker/dockerfile:1
FROM eclipse-temurin:25-jdk AS builder
WORKDIR /build
COPY mvnw pom.xml ./
COPY .mvn .mvn
RUN ./mvnw dependency:go-offline -B
COPY src src
RUN ./mvnw package -DskipTests -B \
    && java -Djarmode=tools -jar target/*.jar extract --layers --launcher --destination extracted

FROM eclipse-temurin:25-jre
WORKDIR /app
RUN groupadd --system app && useradd --system --gid app app
COPY --from=builder --chown=app:app /build/extracted/dependencies/ ./
COPY --from=builder --chown=app:app /build/extracted/spring-boot-loader/ ./
COPY --from=builder --chown=app:app /build/extracted/snapshot-dependencies/ ./
COPY --from=builder --chown=app:app /build/extracted/application/ ./
USER app
ENTRYPOINT ["java", \
  "-XX:+UseContainerSupport", \
  "-XX:MaxRAMPercentage=75.0", \
  "-XX:+CompactObjectHeaders", \
  "org.springframework.boot.loader.launch.JarLauncher"]
```

- **Optional Leyden AOT Cache stage:** Add a training run inside the runtime stage using
  `-XX:AOTCacheOutput=app.aot -Dspring.context.exit=onRefresh` and start production with
  `-XX:AOTCache=app.aot` for faster cold starts.
- **Keep `.dockerignore` tight:** Exclude `.git`, `target/`, `build/`, `.idea/`, and
  local env files; run Flyway migrations as a separate pre-deploy job rather than racing
  inside web container startup.
