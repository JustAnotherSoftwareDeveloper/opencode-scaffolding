# Testing Best Practices

Code-level craft for writing clear, deterministic, low-maintenance JUnit 5/6 and AssertJ
unit tests. For suite-level architecture (Surefire/Failsafe, Spring TestContext caching,
Testcontainers 2.0, WireMock, ArchUnit, PITest, JaCoCo), load `java-testing-guide`.

## Structure, Naming, And Readability

- **Arrange-Act-Assert (AAA):** Keep each test focused on one observable behavior with
  blank lines separating setup, invocation, and assertions. Keep test classes and methods
  package-private (JUnit 5/6 requires neither `public` classes nor `public` methods).
- **Behavior-focused names:** Use descriptive method names or `@Nested` + `@DisplayName`
  grouping (`rejectsInvoiceWhenLineItemsEmpty`, not `test1` or `testCreate`).
- **One test, one failure reason:** Avoid testing five unrelated flows in a single method;
  split distinct edge cases into separate `@Test` or `@ParameterizedTest` cases.

## AssertJ Over Raw JUnit Assertions

Prefer **AssertJ** (`org.assertj.core.api.Assertions.assertThat`) over JUnit `assertEquals`/
`assertTrue` — AssertJ prevents swapped expected/actual arguments and produces actionable
failure diffs:

- **Collections & projections:** Use `assertThat(orders).extracting(Order::id, Order::status).containsExactlyInAnyOrder(tuple(id1, PAID), tuple(id2, PENDING))`
  instead of manual size + index assertions.
- **Deep value comparisons:** Use `assertThat(actual).usingRecursiveComparison().ignoringFields("createdAt").isEqualTo(expected)`
  when comparing complex DTOs with generated timestamps.
- **Narrow exception assertions:** Always verify the exception type *and* key contract
  details (error code, message fragment, or cause):
  ```java
  assertThatThrownBy(() -> service.charge(expiredCard))
      .isInstanceOf(PaymentDeclinedException.class)
      .hasMessageContaining("EXPIRED_CARD")
      .hasNoCause();
  ```
- **Multi-property grouping:** Use `assertSoftly(softly -> { ... })` when asserting
  several independent fields of one response object so all mismatches surface in one run.

## Verified Fakes Over Mockito Sprawl

- **Prefer simple in-memory fakes** implementing your domain repository/gateway interface
  over complex Mockito stubbing chains — fakes verify real state transitions and survive
  internal refactors without brittle `verify(repo, times(1))` breakage.
- **When Mockito is genuinely needed** (narrow external ports, error injection):
  - Use `@ExtendWith(MockitoExtension.class)` (strict stubbing enabled by default — flags
    unused stubs immediately).
  - Never mock value objects, `record`s, JPA entities, or types you do not own deeply
    (e.g., `EntityManager` or `ResultSet` — use Testcontainers integration tests instead).
  - Avoid `Mockito.mockStatic` and deep stubs (`RETURNS_DEEP_STUBS`); both indicate a
    missing constructor-injected collaborator.

## Safe Parametrization And Determinism

- Use `@ParameterizedTest` with `@ValueSource`, `@EnumSource`, `@CsvSource`, or
  `@MethodSource` (returning `Stream<Arguments>`) to cover boundary inputs cleanly. Name
  display patterns (`@ParameterizedTest(name = "{0} -> {1}")`) for readable CI logs.
- **Never use `Thread.sleep`:** Inject `Clock.fixed(Instant.parse("2026-01-15T10:00:00Z"),
  ZoneOffset.UTC)` for time logic, and use `CountDownLatch`/`CompletableFuture` or
  Awaitility for concurrent code.
- **Never rely on test execution order or shared mutable fields:** Create fresh fixtures
  per test method via local helper builders or `@BeforeEach`.
