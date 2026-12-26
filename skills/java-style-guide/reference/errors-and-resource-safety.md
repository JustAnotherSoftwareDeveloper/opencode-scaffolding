# Errors And Resource Safety

Design domain error contracts intentionally, preserve interruption and root causes, and
close every OS/JDBC/stream resource deterministically.

## Exception Hierarchy And Checked vs. Unchecked Policy

- **Unchecked (`RuntimeException` subclasses):** Default for programming bugs, violated
  preconditions (`IllegalArgumentException`, `IllegalStateException`,
  `NullPointerException`), and unrecoverable infrastructure failures. Define a narrow
  domain base exception (e.g., `BillingException extends RuntimeException`) with focused
  subclasses mapped cleanly at transport edges (RFC 9457 `ProblemDetail` or CLI exit codes).
- **Checked exceptions:** Reserve for genuinely recoverable boundary conditions where
  forcing every direct caller to handle failure is part of the API contract. Never catch
  a checked exception just to wrap it in a bare `RuntimeException` with no context, and
  never declare `throws Exception` on production methods.
- **Sealed `Result` ADTs vs. exceptions:** For high-frequency expected domain outcomes
  (declined payments, validation failures, partial batch results), return a `sealed
  interface` outcome (`Settled | Declined | PendingRetry`) instead of throwing exceptions
  for control flow (exception instantiation pays full stack-trace capture cost).
- **Use multi-catch and keep `finally` clean:** Collapse identical handlers with
  multi-catch (`catch (IOException | SQLException ex)`). Never `return` or `throw` from
  inside a `finally` block — doing so silently discards any exception thrown by the `try`
  block.

## Preserving Causes And `InterruptedException`

- **Always preserve causal chains:** Pass the original `Throwable` as the `cause`
  argument (`throw new OrderSyncException("Failed to publish order " + orderId, ex);`).
  Never throw `new MyException(ex.getMessage())`, which destroys the stack trace.
- **Restore interrupt status on `InterruptedException`:** When catching
  `InterruptedException` without rethrowing it directly, restore the thread's interrupt
  flag immediately before exiting:
  ```java
  try {
      semaphore.acquire();
  } catch (InterruptedException ex) {
      Thread.currentThread().interrupt();
      throw new TaskCancelledException("Interrupted while acquiring permit", ex);
  }
  ```
- **Let `Error` and JVM failures propagate:** Catch concrete `Exception` subclasses rather
  than `Throwable` or `Error` so `OutOfMemoryError` and fatal JVM failures are only
  observed at top-level worker/thread boundaries for diagnostic logging.
- **Handle or document every caught exception:** Avoid empty `catch` blocks; when an
  exception is genuinely expected and safe to discard, name it `_` (Java 22+) and add a
  one-line comment explaining why.

## Resource Safety (`try-with-resources`, NIO.2, And Streams)

- **Always use `try-with-resources`** for every `AutoCloseable` (JDBC `Connection`/
  `PreparedStatement`/`ResultSet`, `InputStream`/`OutputStream`, `HttpClient` in Java 21+,
  `ExecutorService` in Java 19+, Hibernate `StatelessSession`). Unlike manual `finally`
  blocks, `try-with-resources` preserves the primary exception and attaches close failures
  as suppressed exceptions (`getSuppressed()`).
- **Close NIO.2 directory and line streams!** `Files.lines(path)`, `Files.walk(dir)`,
  `Files.list(dir)`, and `Files.find(...)` hold open OS file descriptors and **must** be
  opened inside `try-with-resources`:
  ```java
  try (Stream<Path> entries = Files.walk(rootDir)) {
      return entries.filter(Files::isRegularFile).toList();
  }
  ```
- **Bounded stream reads (`readNBytes` / `transferTo`):** Never assume a single
  `InputStream.read(byte[])` call fills the buffer — network and compressed streams
  legitimately return partial reads. Use `readNBytes(maxBytes)` (with a size cap on
  untrusted inputs to prevent OOM instead of unbounded `readAllBytes()`) or
  `inputStream.transferTo(outputStream)`.
- **Load classpath resources via `ClassLoader`, never `src/main/resources`:** Always read
  bundled templates, schemas, or SQL files with `MyClass.class.getResourceAsStream("/templates/invoice.sql")`
  (inside `try-with-resources`, checking for `null`). Hardcoding `Path.of("src/main/resources/...")`
  works in an IDE and crashes in packaged JARs and containers.
- **Explicit UTF-8 on `java.nio.file.Path`/`Files`:** Prefer `Path.of(...)` and `Files`
  over legacy `java.io.File`, and pass `StandardCharsets.UTF_8` explicitly when writing
  portable libraries (even though Java 18+ defaulted charset to UTF-8 via `JEP 400`).
- **Atomic file writes:** Write to a sibling temp file in the target directory, flush, and
  move with `Files.move(tmp, target, StandardCopyOption.REPLACE_EXISTING,
  StandardCopyOption.ATOMIC_MOVE)` (with a clean fallback if cross-filesystem) so readers
  never observe half-written files.
- **Never use `finalize()` or `Object.clone()`:** Both are broken legacy mechanisms; use
  `try-with-resources` (or `java.lang.ref.Cleaner` only for rare native handles) and
  explicit copy factories/constructors.
