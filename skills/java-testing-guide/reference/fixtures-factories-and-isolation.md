# Fixtures, Factories, And Isolation

Keep test data expressive, isolated per test method, and free of hidden shared mutable
state or wall-clock flakiness.

## Fluent Builders, Object Mothers, And Instancio

Avoid giant 12-argument constructors or brittle shared `static` fixture objects mutated
across test methods:

- **Test Data Builders / Object Mothers (default for domain models):** Provide small
  package-private factory helpers with sensible valid defaults and focused overrides
  (`anInvoice().withStatus(OVERDUE).withAmount("42.50").build()`). Readers see immediately
  which single field matters to the test's assertion.
- **Instancio (complex DTOs & deep graphs):** Use **Instancio** when populating large
  nested DTOs or generating randomized valid domain graphs without boilerplate
  (`Instancio.of(OrderRequest.class).set(field(OrderRequest::currency), "USD").create()`).
  Pair with **Datafaker** only when realistic domain formats (emails, IBANs, addresses)
  add genuine test value — always log or fix seeds on failure so runs are reproducible.

## Lifecycle And State Isolation

- **Keep JUnit's default `@TestInstance(Lifecycle.PER_METHOD)`:** A fresh test class
  instance per test method prevents accidental field bleed between tests. Use
  `Lifecycle.PER_CLASS` only when expensive read-only setup cannot be static (and verify
  no mutable instance fields are shared across test methods).
- **Filesystem isolation (`@TempDir`):** Always inject JUnit's `@TempDir Path tempDir`
  for file/export/config tests — never write into `/tmp/my-test` or the repo working
  tree, which collides under parallel execution and leaves dirty untracked files.
- **System properties, locale, and timezone hygiene:** If a test intentionally mutates
  `Locale.setDefault(...)` (e.g., verifying Turkish `tr_TR` locale safety!) or
  `System.setProperty(...)`, always restore the original value in `@AfterEach` / `finally`
  AND guard the test with `@ResourceLock(Resources.LOCALE)` /
  `@ResourceLock(Resources.SYSTEM_PROPERTIES)` so parallel tests never observe the
  temporary mutation.

## Deterministic Time, Randomness, And Flaky-Test Triage

- **Inject `Clock` and `RandomGenerator`:** Pass `Clock.fixed(Instant.parse("2026-06-01T12:00:00Z"),
  ZoneOffset.UTC)` and `new Random(42L)` into services instead of calling `Instant.now()`
  or `LocalDate.now()` statically. Tests that pass in UTC and fail on DST boundaries or
  midnight UTC rollovers are classic clock-coupling bugs.
- **Ephemeral ports only:** Never hardcode ports (`8080`, `5432`, `9092`) in tests; use
  `WebEnvironment.RANDOM_PORT`, WireMock `.dynamicPort()`, and Testcontainers dynamic
  port mapping.
- **Flaky-test root-cause checklist:** When a Java test fails intermittently in CI, check
  these top five causes first:
  1. `Thread.sleep` race instead of Awaitility / latch synchronization.
  2. Unordered `Set` / `Map` iteration or DB query lacking `ORDER BY` asserted with
     `containsExactly` instead of `containsExactlyInAnyOrder`.
  3. Shared DB rows or static caches leaking between tests without cleanup.
  4. Wall-clock `Instant.now()` / timezone / DST boundary drift.
  5. Hardcoded port or missing `@ResourceLock` under parallel JUnit execution.
