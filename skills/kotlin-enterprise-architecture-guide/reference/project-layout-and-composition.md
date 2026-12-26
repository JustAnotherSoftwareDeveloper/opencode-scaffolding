# Project Layout And Composition

Structure Enterprise JVM Kotlin services as cohesive modular monoliths with explicit
dependency inversion before introducing distributed microservices or excessive Gradle
subproject sprawl.

## Package-By-Feature Modular Monolith

- **Group by business capability, not technical layer:** Organize modules or packages
  around capabilities (`com.example.orders`, `com.example.billing`, `com.example.shipping`)
  rather than top-level `controllers/`, `services/`, and `repositories/` buckets.
- **Inward hexagonal dependency direction:** Keep pure domain models, value classes,
  and port interfaces (`OrderRepository`, `PaymentGateway`) free of Ktor, Spring,
  Exposed, or Hibernate imports. Place HTTP routes, Exposed tables/DAOs, and external
  clients in adapter packages (`internal` visibility) pointing inward toward the domain.
- **Enforce boundaries in CI:** Validate cross-feature isolation with Konsist or
  ArchUnit rules so adapters cannot bypass another capability's public facade.

## Multi-Module Gradle Boundaries

Start as a single Gradle module for small services; split into subprojects (`:app`,
`:orders-api`, `:orders-impl`, `:platform-observability`) when compile times, team
ownership, or library reuse justify the extra graph:

- Expose only contracts and DTOs/events from `*-api` modules; mark implementations
  `internal` inside `*-impl` modules.
- Share build logic via `build-logic` convention plugins (see
  `kotlin-tooling-guide -> reference/gradle-and-workspaces.md`).
- For publishable JVM libraries, separate public API packages (`explicitApi()` + KGP
  `abiValidation`) from `internal` implementation packages.

## Composition And Dependency Injection

- **Ktor 3 greenfield default — explicit constructor wiring:** Assemble configuration,
  `DataSource`/HikariCP, Exposed repositories, services, and Ktor route modules inside
  one clear composition root (`fun Application.configureModules(deps: AppDependencies)`).
  Constructor wiring keeps startup instant, compile-time checked, and trivial to test
  with `testApplication` without reflection containers.
- **Optional Koin in larger Ktor services:** Adopt Koin (`koin-ktor`) only when manual
  composition genuinely grows unwieldy, keeping domain classes framework-free with plain
  constructor injection.
- **Spring Boot 4 parity:** Use constructor injection on `val` properties (Spring needs
  no `@Autowired` on a single constructor) and keep `@Configuration` factories slim.
  Never use `@Autowired lateinit var` field injection in production classes.
