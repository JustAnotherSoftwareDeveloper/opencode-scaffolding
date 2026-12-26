# HTTP Mocks And Wire Seams

Keep outbound HTTP tests hermetic, parallel-safe, and faithful to real wire protocols
using **WireMock 3+**, **Pact JVM**, **Spring Cloud Contract**, and OpenAPI / Jackson
wire contract checks.

## WireMock 3+ With JUnit 5/6 (`WireMockExtension`)

Never let unit or integration tests call live third-party internet endpoints. Use
**WireMock 3+** (Jakarta EE / Jetty 11+ compatible) registered programmatically via
JUnit's `@RegisterExtension` with dynamic ports:

```java
class PaymentGatewayClientIT {
    @RegisterExtension
    static WireMockExtension wireMock = WireMockExtension.newInstance()
        .options(wireMockConfig().dynamicPort())
        .build();

    @Test
    void retriesTransientServerFailureAndSucceeds() {
        wireMock.stubFor(post("/v1/charges")
            .inScenario("retry")
            .whenScenarioStateIs(Scenario.STARTED)
            .willReturn(serverError())
            .willSetStateTo("recovered"));
        wireMock.stubFor(post("/v1/charges")
            .inScenario("retry")
            .whenScenarioStateIs("recovered")
            .willReturn(okJson("{\"id\":\"ch_123\",\"status\":\"SETTLED\"}")));

        var client = new PaymentGatewayClient(RestClient.builder().baseUrl(wireMock.baseUrl()).build());
        var outcome = client.charge(sampleRequest());

        assertThat(outcome).isEqualTo(new ChargeResult("ch_123", "SETTLED"));
        wireMock.verify(2, postRequestedFor(urlEqualTo("/v1/charges")));
    }
}
```

- **Always use `.dynamicPort()`:** Hardcoding port `8080` or `8089` breaks parallel JUnit
  runs and collides with local services.
- **Verify stub resets & unmatched requests:** `WireMockExtension` resets mappings
  between tests automatically; verify exact outbound headers (auth, idempotency key,
  `traceparent`), request bodies, and retry counts via `wireMock.verify(...)`.
- **Test real failure modes:** Use WireMock fault injection (`Fault.CONNECTION_RESET_BY_PEER`,
  `Fault.MALFORMED_RESPONSE_CHUNK`, `.withFixedDelay(5000)`) to verify your `RestClient`/
  `HttpClient` read timeouts, circuit breakers, and retry bounds actually trigger.

## Contract Testing (Pact JVM, Spring Cloud Contract, And OpenAPI)

Hand-written WireMock stubs silently drift from real upstream APIs unless backed by a
shared contract:

- **Consumer-driven contracts (`Pact JVM`):** Consumers generate Pact JSON files from
  mock-provider tests and publish them to a Pact Broker; providers replay those pacts in
  CI against their real controllers before deploying breaking changes.
- **Producer-driven contracts (`Spring Cloud Contract`):** Producers define YAML/Groovy
  HTTP or messaging contracts, auto-generate producer verification tests, and publish
  verified WireMock stub JARs consumed downstream via Stub Runner.
- **OpenAPI schema validation:** Validate request/response payloads in `MockMvcTester` /
  `RestTestClient` or WireMock tests against the committed OpenAPI specification
  (e.g., Atlassian Swagger Request Validator) so undocumented fields or status-code
  drift fail CI.

## Jackson 2 → 3 And Wire Snapshot Contracts

When maintaining public JSON APIs or migrating Spring Boot 3 (Jackson 2) → Spring Boot 4
(Jackson 3 `tools.jackson`), lock serialized JSON shapes (date formats, enum strings,
null inclusion, `ProblemDetail` fields) using `@JsonTest` (`JacksonTester`) and explicit
JSON fixture assertions (`JSONAssert.assertEquals(expected, actual, JSONCompareMode.STRICT)`).
