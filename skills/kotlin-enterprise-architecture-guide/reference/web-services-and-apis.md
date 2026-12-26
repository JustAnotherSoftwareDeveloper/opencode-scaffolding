# Web Services And APIs

Default greenfield Enterprise JVM Kotlin web services to **Ktor 3.x +
`kotlinx.serialization`**; provide first-class **Spring Boot 4** parity for brownfield
and enterprise-platform estates.

## Greenfield Default: Ktor 3.x

- **Engine and serialization:** Pair `ktor-server-netty` (or `ktor-server-cio` for
  lightweight services) with `ktor-server-content-negotiation` +
  `ktor-serialization-kotlinx-json`. Configure `Json { ignoreUnknownKeys = true;
  explicitNulls = false }` explicitly rather than relying on defaults.
- **Typed routing and thin handlers:** Keep `routing { ... }` blocks thin — validate and
  deserialize request DTOs (optionally using `ktor-server-resources` for type-safe
  routes), delegate business logic to suspending domain services, and map outcomes to
  explicit HTTP statuses and response DTOs.
- **RFC 9457 Problem Details via `StatusPages`:** Install `StatusPages` once in the
  application module to map validation failures (`RequestValidationException`), domain
  rejections, and unexpected errors into consistent `application/problem+json` payloads
  without leaking internal stack traces or SQL messages.
- **Health probes and graceful shutdown:** Expose separate `/health/live` (process
  liveness) and `/health/ready` (DB/pool readiness) endpoints. Configure Ktor's
  `shutdownGracePeriod` and `shutdownTimeout` so in-flight requests drain cleanly on
  `SIGTERM`.
- **Outbound HTTP (`ktor-client-cio` / `ktor-client-java`):** Reuse a single shared
  `HttpClient` instance per application (never instantiate a new `HttpClient` per
  request), install `HttpTimeout` with explicit connect/request/socket ceilings, and
  close it on `ApplicationStopping`.

## First-Class Parity: Spring Boot 4 (And Boot 3.x Brownfield)

When working in Spring Boot repositories:

- **Spring Boot 4 + JSpecify + Kotlin 2.x:** Spring Framework 7 / Spring Boot 4 uses
  JSpecify nullability natively — Kotlin 2.1+ enforces JSpecify strict nullability by
  default, so Kotlin sees exact non-null and nullable framework contracts without extra
  JSpecify compiler flags (keep `-Xjsr305=strict` only where legacy JSR-305 annotations
  remain).
- **Coroutines + Virtual Threads:** Prefer Spring MVC with **Virtual Threads**
  (`spring.threads.virtual.enabled=true` on JDK 21/25) or `suspend` controller methods
  for I/O-heavy services; reserve Spring WebFlux for true streaming/backpressure
  workloads rather than routine CRUD APIs.
- **Jackson 3 (`tools.jackson`) vs. Jackson 2:** Spring Boot 4 moves default JSON
  handling to Jackson 3 (`tools.jackson.databind.json.JsonMapper`) with Kotlin module
  support. Never allocate `ObjectMapper`/`JsonMapper` per request, and check which
  major Jackson package a brownfield Boot 3.x vs. Boot 4 module uses before writing
  custom serializers.
- **API contracts:** Use Spring's native RFC 9457 `ProblemDetail`, `RestClient` or
  declarative `@HttpExchange` clients with bounded timeouts, Actuator `/actuator/health/
  liveness` and `/readiness`, and keyset pagination for large collections.

## Shared API Design Invariants

- Version breaking HTTP contracts explicitly (path `/v1/...` or negotiated media type).
- Require `Idempotency-Key` headers on non-idempotent mutating endpoints (payments,
  order creation) backed by unique database constraints.
- Never expose database entities or Exposed `ResultRow`s directly over HTTP — always map
  through explicit `@Serializable` or Jackson DTOs.
