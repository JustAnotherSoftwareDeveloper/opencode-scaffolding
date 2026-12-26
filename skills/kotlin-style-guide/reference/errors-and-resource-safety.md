# Errors And Resource Safety

Distinguish expected domain failures from unexpected programming/infrastructure faults,
never break structured coroutine cancellation, and close every resource deterministically.

## Domain Errors vs. Exceptions

- **Expected business outcomes:** Model recoverable domain rejections (not found,
  insufficient funds, validation errors, conflict) with a `sealed interface` result type
  so callers handle every outcome exhaustively at compile time.
- **Programming bugs and unrecoverable faults:** Throw `IllegalArgumentException`
  (`require`), `IllegalStateException` (`check`), or infrastructure exceptions for
  broken invariants, corrupted state, or unexpected I/O failures.
- **Causal chaining:** Always pass the original `Throwable` as the cause when wrapping
  (`throw StorageException("Failed loading order $id", e)`). Never discard stack traces
  by forwarding only `e.message`.

## The `runCatching` And `CancellationException` Trap

`runCatching { ... }` and broad `catch (e: Throwable)` / `catch (e: Exception)` blocks
catch **`CancellationException`**, silently breaking structured concurrency and hanging
parent scopes or Android `ViewModel`s:

```kotlin
// Bad: swallows CancellationException inside a suspend function
suspend fun fetchProfile(id: UserId): Result<Profile> =
    runCatching { api.getProfile(id) }

// Good: always rethrow CancellationException
suspend fun fetchProfile(id: UserId): Profile? = try {
    api.getProfile(id)
} catch (e: CancellationException) {
    throw e
} catch (e: IOException) {
    logger.warn(e) { "Transient failure loading profile $id" }
    null
}
```

- Never catch `Error` (`OutOfMemoryError`, `StackOverflowError`) or bare `Throwable`
  unless at a top-level boundary that rethrows `CancellationException` and fatal JVM
  `Error`s.
- In repositories using a shared `suspendRunCatching` helper, verify it explicitly
  rethrows `CancellationException` before wrapping failures.

## Deterministic Resource Safety

- **Use `.use { ... }` on every `AutoCloseable` / `Closeable`:** Files, JDBC
  connections/statements, HTTP response bodies, `ZipInputStream`, Android `Cursor`s, and
  `Files.lines`/`Files.walk` streams must always be scoped in `.use { ... }`.
- **Explicit UTF-8 and classpath loading:** Pass `Charsets.UTF_8` explicitly on file and
  stream helpers. Load bundled resources via `MyClass::class.java.getResourceAsStream("/path")`
  inside `.use { ... }` rather than `File("src/main/resources/...")` (which breaks inside
  packaged JARs and Android/Docker containers).
- **Bounded reads:** Cap untrusted stream sizes before buffering into `ByteArray` or
  `String` so malformed uploads cannot exhaust heap memory.
- **Avoid `finalize()`:** Never rely on JVM finalizers or GC for closing OS handles.
