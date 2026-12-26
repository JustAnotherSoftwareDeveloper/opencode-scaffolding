# Project Layout And Composition

Structure enterprise Java repositories as **package-by-feature modular monoliths** (or
clean multi-module Maven reactors) with explicit public capability APIs, package-private
internals, and inward-pointing dependencies.

## Greenfield Default Layout (Single-Module Application / Service)

Use standard Maven `src/main/java` and `src/test/java` roots organized by business
capability rather than horizontal technical layers (`controllers/`, `services/`, `dao/`):

```text
order-service/
  pom.xml                                  # Maven 3.9/4.0, BOMs, Enforcer, Spotless, Error Prone/NullAway
  mvnw / mvnw.cmd / .mvn/                  # Maven Wrapper + .mvn/jvm.config (--add-exports)
  src/
    main/
      java/com/acme/orders/
        Application.java                   # thin Spring Boot (or plain main) entrypoint
        shared/                            # tiny domain-neutral primitives (Clock config, ProblemDetail, Money)
          package-info.java                # @NullMarked
          Money.java
        billing/                           # cohesive business capability
          package-info.java                # @NullMarked
          BillingService.java              # public capability facade
          InvoiceDto.java                  # public immutable record
          BillingException.java            # public domain exception
          internal/                        # or package-private classes in billing/
            InvoiceEntity.java             # Hibernate @Entity (never leaked to controllers)
            InvoiceRepository.java         # package-private Spring Data JPA repository
            BillingController.java         # thin HTTP adapter calling BillingService
            PaymentGatewayClient.java      # outbound RestClient adapter
      resources/
        application.yml
        db/migration/                      # committed Flyway SQL migrations (V1__init.sql)
    test/
      java/com/acme/orders/
        ArchitectureTest.java              # ArchUnit boundary & cycle rules
        billing/
          BillingServiceTest.java          # fast unit test (*Test, Surefire)
          BillingFlowIT.java               # Testcontainers 2.0 integration test (*IT, Failsafe)
```

## Multi-Module Maven Reactor Layout

Split into a multi-module Maven reactor when sharing domain contracts across multiple
deployables (e.g., `orders-api`, `orders-worker`, `orders-cli`) or publishing a separate
client SDK:

- Keep a root parent `pom.xml` with `<packaging>pom</packaging>`, `<dependencyManagement>`,
  and `<pluginManagement>`.
- Separate deployable modules (`app-web`, `app-worker`), reusable domain/client modules
  (`orders-domain`, `orders-client`), and a last-ordered `coverage-report` aggregator
  module for JaCoCo (see `java-testing-guide -> reference/coverage-and-ci-verification.md`).
- Enforce acyclic module dependencies: deployables depend on domain/client modules, never
  the reverse.

## Dependency Direction And Boundary Enforcement

- **Inward dependency direction:** Controllers, CLI commands, and message consumers depend
  on capability facades (`BillingService`) and DTO `record`s; domain logic never imports
  Servlet types (`HttpServletRequest`), Picocli annotations, or Kafka consumer APIs.
- **Never leak JPA `@Entity` classes across HTTP or module boundaries:** Map entities to
  immutable DTO `record`s inside the transactional service boundary so lazy proxies never
  escape to JSON serialization.
- **Enforce boundaries mechanically:** Use **Spring Modulith** (automatically treats
  top-level packages under the application root as modules and blocks access to `internal/`
  sub-packages) or **ArchUnit** tests (`java-testing-guide -> reference/concurrency-cli-and-architecture-testing.md`).

## Constructor DI And Composition Root

- Always use **constructor injection** into `private final` fields (Spring automatically
  wires a single constructor without `@Autowired`). Ban `@Autowired` field injection and
  static service locators.
- For **plain zero-framework Java** applications and CLIs, wire configuration, pools,
  clients, repositories, and services inside one explicit `AppContext` / `Bootstrap`
  composition root implementing `AutoCloseable` so teardown order is deterministic.

## Publishable JVM Library Layout

For external libraries published to Maven Central or an internal artifact repo, separate
the public API package (`com.acme.lib`) from internal packages (`com.acme.lib.internal`),
declare `Automatic-Module-Name` (or `module-info.java` exporting only public packages),
and keep SPI interfaces narrow and binary-compatible under JLS Ch. 13.
