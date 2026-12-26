# Web Services And APIs

Default greenfield Java web services to **Spring Boot 4.0** (Spring Framework 7, Jakarta
EE 11 / Servlet 6.1, JSpecify, Jackson 3, Virtual Threads). Preserve existing frameworks
in brownfield estates (Spring Boot 3.5 LTS, Jakarta EE 10/11, Quarkus, Micronaut, or
plain Java).

## Spring Boot 4 / Framework 7 Production Patterns

- **Servlet 6.1 + Virtual Threads:** Enable virtual threads (`spring.threads.virtual.enabled=true`)
  on Java 25 LTS (`JEP 491` removes `synchronized` carrier-thread pinning) and stay on
  blocking, readable Spring MVC rather than adopting WebFlux reactive complexity unless
  building true streaming/backpressure proxies. Note Spring Boot 4 targets Tomcat 11 or
  Jetty 12.1 (embedded **Undertow was removed** due to lack of Servlet 6.1 support).
- **Thin controllers with record DTOs:** Validate inbound request `record`s with `@Valid`
  (Jakarta Bean Validation), delegate immediately to a domain service facade, and return
  immutable response `record`s. Never bind HTTP request bodies directly to JPA `@Entity`
  classes (prevents mass-assignment vulnerabilities and lazy-proxy serialization failures).
- **Native API versioning (Spring Framework 7):** Use Spring's built-in API versioning
  support (path, header, or media-type versioning) instead of fragile custom
  `HandlerInterceptor` workarounds when evolving public endpoints.
- **Outbound HTTP (`RestClient` & HTTP Service Interfaces):** Use Spring's synchronous
  `RestClient` (backed by JDK `HttpClient` or Apache HttpClient 5 with explicit connect +
  read timeouts) and declarative `@HttpExchange` interfaces — retire legacy `RestTemplate`.

## Jackson 3 (`tools.jackson`) vs. Jackson 2 Coexistence Trap

Spring Boot 4 defaults to **Jackson 3** (`tools.jackson.databind.json.JsonMapper`):

- Core classes and group IDs moved to `tools.jackson.*`, while **`jackson-annotations`
  remained under `com.fasterxml.jackson.annotation.*`**. Existing DTOs compile unchanged
  even when custom `com.fasterxml.jackson.databind.ObjectMapper` beans or legacy
  `Jackson2ObjectMapperBuilderCustomizer` beans silently stop taking effect.
- Customize Jackson 3 via `JsonMapperBuilderCustomizer` (`tools.jackson`), and note
  Spring Boot 4 auto-discovers all Jackson 3 modules on the classpath (disable via
  `spring.jackson.find-and-add-modules=false` if unintended modules register).
- During phased Spring Boot 3 → 4 migrations, bridge legacy consumers temporarily with
  `spring-boot-jackson2` (`spring.jackson2.*` properties) or
  `spring.jackson.use-jackson2-defaults=true` and lock JSON wire payloads with contract
  tests before removing the bridge.

## RFC 9457 Errors, Probes, Graceful Shutdown, And Pagination

- **RFC 9457 `ProblemDetail`:** Enable `spring.mvc.problemdetails.enabled=true` and map
  domain exceptions in one `@RestControllerAdvice` to `ProblemDetail` (`type`, `title`,
  `status`, `detail`, `instance`, plus safe extension fields like `errorCode`). Log 5xx
  errors once with full stack trace and return opaque messages to clients; log 4xx at
  debug/info without stack-trace spam.
- **Health probes:** Expose Actuator liveness (`/actuator/health/liveness`) and readiness
  (`/actuator/health/readiness`) via `management.endpoint.health.probes.enabled=true`.
  Keep liveness strictly process-local (never check external DB/APIs in liveness or a DB
  hiccup triggers a cascading Kubernetes restart storm); bind dependency checks to
  readiness. Never expose `/actuator/env`, `/actuator/heapdump`, or `/actuator/beans` on
  public ingress ports.
- **Graceful shutdown:** Set `server.shutdown=graceful` and
  `spring.lifecycle.timeout-per-shutdown-phase=30s` (aligned below Kubernetes
  `terminationGracePeriodSeconds`) so in-flight HTTP requests drain before the HikariCP
  pool closes.
- **Pagination:** Default to **keyset (cursor) pagination** (`WHERE (created_at, id) <
  (:ts, :id) ORDER BY created_at DESC, id DESC LIMIT :limit`) on large tables; reserve
  offset pagination (`Pageable`) for small bounded admin tables and cap `max-page-size`.

## Brownfield And Non-Spring Enterprise Stacks

- **Spring Boot 3.5 LTS (brownfield):** Uses Jackson 2 (`com.fasterxml.jackson`), JUnit 5,
  `RestClient` (introduced in 3.2), `ProblemDetail`, and `-Djarmode=tools` (3.3+). Keep
  `spring.jpa.open-in-view=false` and virtual threads gated on Java 24/25+ (`JEP 491`).
- **Jakarta EE 10/11 (WildFly, OpenLiberty, Payara):** Use CDI constructor injection
  (`@ApplicationScoped`), JAX-RS (`@Path`, `ExceptionMapper` returning RFC 9457),
  MicroProfile Config/Health/Telemetry, and Jakarta Persistence 3.1/3.2.
- **Quarkus & Micronaut:** Leverage build-time DI/AOT and GraalVM Native readiness; keep
  blocking JPA/JDBC endpoints annotated cleanly (`@RunOnVirtualThread` in Quarkus) and
  preserve Panache/Micronaut Data conventions where established.
- **Plain zero-framework Java:** Combine JDK `java.net.http.HttpClient`, Javalin or
  Helidon Níma (virtual-thread-native), HikariCP, and jOOQ/JDBC inside a single
  `AutoCloseable` composition root when minimal footprint or zero framework magic is
  required.
