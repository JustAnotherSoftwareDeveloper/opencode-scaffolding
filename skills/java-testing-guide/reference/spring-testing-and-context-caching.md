# Spring Testing And Context Caching

Spring Boot's test framework spans narrow slices through full-stack runs — and becomes
the primary cause of 20-minute CI builds whenever `TestContext` caching breaks.

## Spring TestContext Caching Discipline

Spring caches loaded `ApplicationContext` instances across test classes keyed by the
exact configuration tuple: `@ContextConfiguration` classes, `@ActiveProfiles`,
`@TestPropertySource` / `@SpringBootTest(properties = ...)`, `@DynamicPropertySource`,
and bean overrides (`@MockitoBean`, `@MockitoSpyBean`, `@TestBean`).

- **Avoid context explosion:** Every unique `@MockitoBean` field or `@TestPropertySource`
  value on a test class forces Spring to boot a **brand-new** application context (and
  potentially re-run Hibernate/Flyway startup).
- **Consolidate into 1–2 shared contexts:** Define a single base integration test
  configuration (or meta-annotation `@IntegrationTest`) with uniform profiles, shared
  singleton `@ServiceConnection` Testcontainers, and WireMock URLs so all `*IT` classes
  reuse one cached context.
- **Ban casual `@DirtiesContext`:** `@DirtiesContext` destroys the cached context and
  multiplies suite runtime. Fix state pollution via DB cleanup, WireMock stub resets, or
  cache clears instead. Enable `logging.level.org.springframework.test.context.cache=DEBUG`
  when diagnosing slow CI builds to count total contexts created.

## Spring Boot 4 Bean Overrides (`@MockitoBean` Replaces `@MockBean`)

Spring Boot 4 **removed** `@MockBean` and `@SpyBean` (`org.springframework.boot.test.mock.mockito`,
deprecated in 3.4):

- Use **`@MockitoBean`** and **`@MockitoSpyBean`** from
  `org.springframework.test.context.bean.override.mockito`, or framework-agnostic
  **`@TestBean`** for fake implementations.
- Remember that `@MockitoBean` alters the TestContext cache key — reserve it for thin
  `@WebMvcTest` slices or place shared external-gateway overrides in one common test
  configuration class.

## Slice Tests vs. Full `@SpringBootTest`

Always run pure domain tests with **zero Spring context** first (milliseconds). Reach
for Spring slices only when verifying framework wiring:

- **`@WebMvcTest(OrderController.class)` — `MockMvcTester` vs. `RestTestClient`:**
  - **`MockMvcTester`** (Spring 6.2+/Boot 3.4+/4.0, autowired directly): AssertJ-native
    fluent assertions, best for MVC handler chains, validation errors, `ProblemDetail`,
    exception resolvers, and multipart uploads.
  - **`RestTestClient`** (Spring Boot 4, add `@AutoConfigureRestTestClient`): unified
    WebTestClient-style API with typed Jackson deserialization into `record` DTOs.
- **`@DataJpaTest` — CRITICAL H2-replacement trap:** By default, `@DataJpaTest`
  **replaces your PostgreSQL DataSource with an embedded H2 database**, silently masking
  PostgreSQL SQL, JSONB, sequence, and Flyway bugs. Always pair `@DataJpaTest` with
  `@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)` and a
  real PostgreSQL Testcontainer.
- **`@JsonTest` (`JacksonTester`) & `@RestClientTest`:** Fast, targeted slices for
  Jackson 3/2 serialization contracts and `RestClient` HTTP parsing without booting the
  full app.
- **`@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)`:** Use for true
  end-to-end `*IT` tests over real HTTP + filters + Spring Security + Hibernate + Flyway
  using `RestTestClient` or `WebTestClient`.

## Spring Security, Spring Modulith, And Dev/Test Parity

- **Spring Security tests:** Verify all three authorization outcomes (`401` unauthenticated,
  `403` wrong role/scope, `200` authorized) using `SecurityMockMvcRequestPostProcessors`
  (`jwt()`, `csrf()`, `user(...)`) or `@WithMockUser` — never disable Spring Security in
  `@WebMvcTest` just to make tests pass.
- **Spring Modulith (`@ApplicationModuleTest`):** Boot a single domain module in isolation
  and assert asynchronous outbox/domain events deterministically via Spring Modulith's
  `Scenario` API (`scenario.stimulate(...).andWaitForEventOfType(OrderPlaced.class)...`).
- **Local dev + test Testcontainers parity:** Put `@ServiceConnection` container beans in
  one `@TestConfiguration(proxyBeanMethods = false)` class and reuse it both in `*IT`
  tests (`@Import(TestcontainersConfiguration.class)`) and local startup via
  `SpringApplication.from(Application::main).with(TestcontainersConfiguration.class).run(args)`.
