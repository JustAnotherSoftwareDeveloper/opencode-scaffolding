# Enterprise Spring And Ktor Testing

Test HTTP routing, serialization, authentication, and error mapping in-process at high
speed without spinning up external network sockets unnecessarily.

## Greenfield Default: Ktor 3 `testApplication`

Ktor 3's `io.ktor:ktor-server-test-host` executes the real Ktor pipeline (routing,
`ContentNegotiation`, `StatusPages`, auth plugins, headers) in-memory in milliseconds:

```kotlin
@Test
fun returnsProblemDetailsOnInvalidOrderPayload() = testApplication {
    application {
        configureSerialization()
        configureStatusPages()
        configureOrderRoutes(FakeOrderService())
    }
    val jsonClient = createClient {
        install(ContentNegotiation) { json() }
    }

    val response = jsonClient.post("/v1/orders") {
        contentType(ContentType.Application.Json)
        setBody("""{"items":[]}""")
    }

    assertThat(response.status).isEqualTo(HttpStatusCode.BadRequest)
    assertThat(response.contentType()?.withoutParameters())
        .isEqualTo(ContentType.Application.ProblemJson)
}
```

- **Mocking outbound Ktor Client calls:** Use `ktor-client-mock` (`MockEngine`) for unit
  testing API clients without sockets, and WireMock 3 when verifying full HTTP/TLS/timeout
  wire behavior.
- **Avoid double-starting full production wiring inside unit route tests:** Pass fake
  services into `configureOrderRoutes(...)`; keep full `Application.module()` wiring
  tests paired with Testcontainers in the integration suite.

## First-Class Parity: Spring Boot 4 Testing

When testing Spring Boot 4 Kotlin services:

- **Protect Spring TestContext caching:** Every distinct combination of `@ActiveProfiles`,
  `@TestPropertySource`, or `@MockitoBean` spawns a brand-new Spring `ApplicationContext`
  and slows CI dramatically. Share a single base integration test class with consistent
  configuration and avoid `@DirtiesContext` unless mutating global singleton state is
  unavoidable.
- **Spring Boot 4 bean overrides:** Use `@MockitoBean`, `@MockitoSpyBean`, and
  `@TestBean` (`org.springframework.test.context.bean.override.mockito.*`) — legacy
  `@MockBean` / `@SpyBean` were removed in Spring Boot 4.
- **Web and HTTP assertions:** Prefer `MockMvcTester` (AssertJ-fluent in-process MVC) or
  `RestTestClient` / `WebTestClient` (for real server port or reactive/coroutine
  endpoints) and assert RFC 9457 `ProblemDetail` status, type, and error fields.
- **Data slice trap:** In `@DataJpaTest`, always add
  `@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)` paired
  with Testcontainers Postgres so tests never silently run against H2.
