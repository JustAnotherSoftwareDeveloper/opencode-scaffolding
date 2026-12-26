# Fixtures, Factories, And Property Testing

Keep test fixtures concise, immutable, and isolated per test so suites run safely in
parallel without order-dependent flakiness.

## Kotlin Default-Argument Test Factories

Kotlin's named and default arguments replace verbose Java builder classes:

```kotlin
fun anOrder(
    id: OrderId = OrderId("ord-1"),
    status: OrderStatus = OrderStatus.Pending,
    totalCents: Long = 2_500,
    createdAt: Instant = FIXED_NOW,
): Order = Order(id = id, status = status, totalCents = totalCents, createdAt = createdAt)
```

- Place shared factories in a dedicated `testFixtures` Gradle source set
  (`java-test-fixtures` plugin) or a `:core:testing` module in Android repos so feature
  modules reuse domain fakes and fixtures without duplicating boilerplate.
- Never share mutable collections, mutable fakes, or static counters across test methods.

## Deterministic Clocks, IDs, And Filesystems

- **Inject a fake `kotlin.time.Clock` (Kotlin 2.3+) or `java.time.Clock`:** Control
  timestamps, token expirations, and retry windows deterministically (`FakeClock(FIXED_NOW)`
  with `advanceBy(5.minutes)`).
- **Inject ID / UUID generators** when exact generated IDs matter in snapshot or event
  assertions.
- **Use JUnit `@TempDir`** (never hardcoded `/tmp/my-test`) for filesystem tests so
  parallel runs never collide and cleanup is guaranteed.

## Property-Based Testing With Kotest (`checkAll`)

Even in JUnit 5 suites, `io.kotest:kotest-property` works standalone inside regular
`@Test` methods via `runTest { checkAll(Arb.string(), Arb.long(0..10_000)) { ... } }`:

- Apply property tests to pure invariants: serialization round-trips (`encode → decode`),
  money/pricing arithmetic, parser edge cases, state-machine transitions, and idempotency
  laws.
- Log or fix seeds (`PropTestConfig(seed = ...)`) when shrinking finds a counterexample
  and promote the shrunk input into a permanent regression `@Test`.

## Flaky-Test Discipline

- Eliminate root causes immediately (wall-clock reads, unseeded randomness, shared DB
  rows, hardcoded TCP ports, missing `advanceUntilIdle()`, or background thread leaks).
- Never mask flakiness with global test retry loops or `Thread.sleep`.
