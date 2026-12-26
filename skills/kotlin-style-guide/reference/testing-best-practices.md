# Testing Best Practices

Code-level Kotlin unit testing craft shared across Enterprise JVM and Android modules.
For test suite architecture, Testcontainers, Robolectric, Compose UI, screenshot, and
GMD layers, load `kotlin-testing-guide`.

## Test Naming And Structure

- Use clear backticked behavior names in JVM unit tests (`@Test fun \`rejects expired coupon at checkout\`()`)
  or idiomatic camelCase (`fun rejectsExpiredCouponAtCheckout()`) in Android instrumented
  tests (Android DEX restricts spaces/special characters in method names on older API
  levels).
- Structure every test with explicit Arrange / Act / Assert phases and keep each test
  focused on one behavioral contract.
- Put shared fixture builders in concise helper functions with sensible default arguments
  (`fun aUser(id: UserId = UserId("u-1"), active: Boolean = true) = ...`) rather than
  mutating shared mutable test state across tests.

## Assertions (`AssertK` / `kotlin.test`)

- Prefer fluent, type-safe **`AssertK`** assertions (`assertThat(order).isEqualTo(expected)`,
  `assertThat(items).containsExactly(...)`, `assertFailure { ... }.isInstanceOf<...>`) or
  `kotlin.test` (`assertEquals`, `assertFailsWith`) — preserve Kotest matchers
  (`shouldBe`, `shouldThrow`) in repos using Kotest.
- Assert narrow exception types and specific domain error variants rather than bare
  `assertFails { ... }`.

## Deterministic Coroutines, Flow, And Time

- Wrap suspending tests in `runTest { ... }` from `kotlinx-coroutines-test` and inject
  the test's `StandardTestDispatcher(testScheduler)` into the subject under test. Never
  use `Thread.sleep(...)` or real wall-clock delays.
- Use **Cash App `Turbine`** (`flow.test { ... }`) to assert `Flow` and `StateFlow`
  emissions deterministically:

```kotlin
@Test
fun emitsLoadedStateAfterRefresh() = runTest {
    val testDispatcher = StandardTestDispatcher(testScheduler)
    val viewModel = OrdersViewModel(FakeOrdersRepository(sampleOrders), testDispatcher)
    viewModel.uiState.test {
        assertThat(awaitItem()).isEqualTo(OrdersUiState.Loading)
        assertThat(awaitItem()).isEqualTo(OrdersUiState.Content(sampleOrders))
        cancelAndIgnoreRemainingEvents()
    }
}
```

- Inject a fake `kotlin.time.Clock` (or `java.time.Clock`) instead of reading
  `Clock.System.now()` or `Instant.now()` directly so expiration, retry backoff, and
  timestamps never flake.

## Verified Fakes Over `MockK` Sprawl

- **Prefer lightweight handwritten fakes** for repositories, caches, clocks, and state
  stores — fakes verify real state transitions and survive internal refactors.
- **Reserve `MockK`** (`mockk()`, `coEvery`, `coVerify`) for thin external boundaries
  (analytics sinks, third-party SDK gateways) or narrow interaction checks where a fake
  would duplicate complex protocol behavior. Avoid `mockk(relaxed = true)` on domain
  types — relaxed mocks silently return empty defaults that mask real bugs.
