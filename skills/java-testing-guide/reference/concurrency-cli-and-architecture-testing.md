# Concurrency, CLI, And Architecture Testing

Verify concurrent/virtual-thread behavior without `Thread.sleep`, test Picocli CLIs both
in-process and as real subprocesses, and lock down package/layer architecture in CI with
**ArchUnit**.

## Async, Virtual-Thread, And Scheduled Code Testing

- **Ban `Thread.sleep`:** Arbitrary sleeps either slow suites down unnecessarily or flake
  under CI CPU contention.
  - For polling eventually-consistent side effects (Kafka consumers, outbox publishers,
    async listeners), use **Awaitility** with bounded timeouts:
    ```java
    await()
        .atMost(Duration.ofSeconds(5))
        .pollInterval(Duration.ofMillis(50))
        .untilAsserted(() -> assertThat(outboxRepo.findPending()).isEmpty());
    ```
  - For deterministic multi-thread coordination (race conditions, semaphore bounds,
    cancellation), use `CountDownLatch`, `CyclicBarrier`, `Phaser`, or `CompletableFuture`
    with bounded `.get(5, TimeUnit.SECONDS)` timeouts.
- **Test interruption and timeout paths explicitly:** Verify that blocking methods
  respect `Thread.interrupt()` (restoring interrupt status) and that `Semaphore.tryAcquire`
  / `RestClient` timeouts fail fast under saturation.

## JUnit Parallel Execution And `@ResourceLock`

Enable parallel JUnit execution in `src/test/resources/junit-platform.properties` only
after confirming unit tests hold zero shared mutable state:

```properties
junit.jupiter.execution.parallel.enabled = true
junit.jupiter.execution.parallel.mode.default = same_thread
junit.jupiter.execution.parallel.mode.classes.default = concurrent
```

- Start with class-level concurrency (`classes.default = concurrent`,
  `mode.default = same_thread`) before enabling method-level concurrency.
- Annotate any test touching global JVM state (`Locale`, `TimeZone`, `System.out`, system
  properties, or a shared DB table) with `@ResourceLock(value = ..., mode = READ_WRITE)`
  or `@Execution(ExecutionMode.SAME_THREAD)`.

## CLI Testing (In-Process Picocli + Subprocess / Native Image)

Test Java CLIs at two layers:

1. **Fast in-process `*Test` (milliseconds):** Construct `CommandLine` with injected fake
   services and capture `StringWriter` output via `.setOut(new PrintWriter(out))` and
   `.setErr(new PrintWriter(err))`. Assert exit code, valid JSON on `stdout`, diagnostics
   isolated to `stderr`, and `--help` / invalid-arg exit code `2`.
2. **Real subprocess `*IT` (packaging/native smoke test):** Execute the built JAR or
   GraalVM Native Image via `ProcessBuilder` with `NO_COLOR=1`, non-TTY stdin, and
   explicit working directory (`@TempDir`). Assert process exit code, stdout JSON parsing,
   and stderr cleanliness outside the JUnit JVM.

## ArchUnit Architectural Enforcement (`FreezingArchRule`)

Run **ArchUnit** as a fast Surefire `*Test` suite (`ArchitectureTest.java`) so
architectural drift fails compilation/unit CI in ~1–2 seconds without Docker:

- **Enforce capability boundaries and zero cycles:**
  - `slices().matching("com.acme.orders.(*)..").should().beFreeOfCycles()`
  - Block sibling capabilities from accessing `..internal..` packages.
  - Block domain packages from depending on `org.springframework.web..`, `jakarta.servlet..`,
    or `picocli..`.
- **Enforce coding & Hibernate guardrails mechanically:**
  - `GeneralCodingRules.NO_CLASSES_SHOULD_USE_FIELD_INJECTION` (bans `@Autowired` fields)
  - `GeneralCodingRules.NO_CLASSES_SHOULD_ACCESS_STANDARD_STREAMS` (bans `System.out`)
  - Ban `java.util.Date` / `SimpleDateFormat` in new code and assert `@Entity` classes are
    not returned from `@RestController` methods.
- **Brownfield adoption with `FreezingArchRule`:** Wrap new rules in
  `FreezingArchRule.freeze(rule)` (`archunit_store/` committed to Git). Existing legacy
  violations are recorded once and tolerated while any **new** violation fails CI
  immediately — and fixed violations automatically shrink the freeze store.
