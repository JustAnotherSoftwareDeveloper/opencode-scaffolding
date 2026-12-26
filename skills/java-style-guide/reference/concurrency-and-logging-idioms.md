# Concurrency And Logging Idioms

Write code-level concurrent logic that plays cleanly with Java 25 virtual threads, and
emit structured, secret-free SLF4J 2.x logs once at the right boundary.

## `ScopedValue` vs. `ThreadLocal` On Virtual Threads

- **Prefer `ScopedValue` (Java 25 `JEP 506`):** Virtual threads scale to hundreds of
  thousands of concurrent tasks; caching buffers or mutable context in `ThreadLocal`
  multiplies heap usage per virtual thread and risks leaks when forgotten. Use immutable,
  lexically bounded `ScopedValue.where(TENANT_ID, tenantId).call(...)` for request context
  propagation across methods and child tasks.
- **Brownfield `ThreadLocal` hygiene (Java 17/21):** When `ThreadLocal` is unavoidable,
  always clear it in a `finally` block (`CURRENT.remove()`) to prevent cross-request data
  bleed on pooled platform threads and memory retention on virtual threads.

## Safe Publication, `synchronized`, And Concurrent Collections

- **Publish shared state safely:** Initialize shared immutable fields as `final` so the
  Java Memory Model guarantees safe publication across threads. When lazy initialization
  is required, prefer an initialization-on-demand holder class or `AtomicReference`; if
  using double-checked locking, the field **must** be `volatile` (non-volatile DCL exposes
  partially constructed objects).
- **JDK 21 vs. JDK 24/25 (`JEP 491`) threshold:** On Java 24/25 LTS, blocking inside a
  `synchronized` monitor unmounts virtual threads cleanly without pinning carrier threads.
  On Java 21 LTS, prefer `ReentrantLock` around any critical section that performs I/O or
  blocking waits; keep lock scopes short in all versions.
- **`ConcurrentHashMap` atomic pitfalls:** Never perform blocking I/O or recursive map
  updates (`map.put(...)` / `map.computeIfAbsent(...)` on another key) inside
  `computeIfAbsent`/`compute` — it holds bucket locks and can deadlock on the same bucket
  hash. Reject `Collections.synchronizedMap` and legacy `Hashtable`/`Vector`.
- **`ExecutorService` shutdown and `Future` exception hygiene:**
  - On Java 19+, wrap scoped executors in `try-with-resources` (`ExecutorService.close()`
    performs graceful shutdown and awaits completion). On Java 17, call `shutdown()`,
    `awaitTermination(...)`, and `shutdownNow()` on timeout while preserving interrupt
    status.
  - Always observe the `Future<?>` returned by `executor.submit(...)` (or handle failures
    inside the task). Unchecked `submit()` silently swallows thrown exceptions inside the
    discarded `Future` (caught by Error Prone's `FutureReturnValueIgnored`).
- **`CompletableFuture` executor traps:** Never run blocking I/O inside
  `CompletableFuture.supplyAsync(fn)` without an explicit executor — it defaults to
  `ForkJoinPool.commonPool()`, starving CPU-bound parallel work across the entire JVM.
  Pass a dedicated virtual-thread or bounded executor (`Executors.newVirtualThreadPerTaskExecutor()`
  for I/O with a `Semaphore` bound) and always attach timeouts (`.orTimeout(...)`).
- **Preview-API discipline (`StructuredTaskScope`):** `StructuredTaskScope` remains a
  preview API through Java 25 (`JEP 505`). Use standard `ExecutorService` / virtual
  threads unless the project explicitly enables `--enable-preview`.
- **Immutability first:** Share immutable `record`s across threads instead of coordinating
  mutable state; when mutable counters or flags are needed, use `AtomicLong`/`LongAdder`/
  `AtomicReference` rather than raw `volatile` check-then-act races.

## SLF4J 2.x Structured Logging Idioms

- **Use SLF4J 2.x fluent API** (`org.slf4j.Logger`) with structured key-value pairs so
  JSON encoders emit first-class searchable fields instead of regex-parsed strings:
  ```java
  private static final Logger log = LoggerFactory.getLogger(InvoiceService.class);

  log.atInfo()
      .addKeyValue("invoiceId", invoice.id())
      .addKeyValue("itemCount", invoice.items().size())
      .log("Invoice finalized");
  ```
- **Lazy formatting, zero string concatenation:** Never build log messages with `+` or
  `String.format` inside `log.debug(...)`; use `{}` placeholders or fluent
  `addKeyValue("payload", () -> summarize(payload))` suppliers so disabled levels pay zero
  allocation cost.
- **Log once at the boundary, never log-and-rethrow:** Catching an exception, logging its
  stack trace, and rethrowing it produces duplicate alerts and noisy logs for a single
  failure. Let exceptions propagate to the top-level HTTP `@RestControllerAdvice`, worker
  error handler, or CLI exception handler where they are logged once with full context.
- **Never log secrets or raw PII:** Exclude bearer tokens, passwords, session cookies,
  API keys, and full card/SSN numbers from log fields and `toString()` implementations.
- **Never use `System.out.println` or `ex.printStackTrace()`** in libraries or services
  (bypasses structured logging, drops correlation IDs, and corrupts CLI JSON stdout).
