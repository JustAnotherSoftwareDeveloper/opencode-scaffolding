# Nullability, Generics, And Types

Kotlin's K2 compiler delivers stronger smart casts, native JSpecify support, and context
parameters — design types so nullability and variance errors fail at compile time.

## Null Safety And Sealing Java Platform Types

- **Ban casual `!!`:** Replace `value!!` with safe calls (`?.`), Elvis defaults (`?:`),
  `requireNotNull(value) { "diagnostic context" }`, or `checkNotNull(...)` so failures
  carry actionable invariants instead of bare `NullPointerException`.
- **Seal Java platform types (`T!`) at the interop boundary:** Unannotated Java methods
  return platform types that disable Kotlin's null checks. Always write an explicit
  nullable or non-null Kotlin type on every public property, function return, or boundary
  wrapper calling unannotated Java code:

```kotlin
// Bad: leaks String! platform type into callers
fun currentUserHeader(req: HttpServletRequest) = req.getHeader("X-User-Id")

// Good: explicit nullable type sealed at boundary
fun currentUserHeader(req: HttpServletRequest): String? = req.getHeader("X-User-Id")
```

- **Avoid `lateinit var` where constructor injection or `by lazy` fits:** Reserve
  `lateinit` for framework lifecycle injection points (Android `Activity`/Hilt field
  injection, JUnit `@BeforeEach`) where constructors cannot receive the dependency.
- **K2 smart casts:** Let K2 narrow local `val`s, sealed branches, and boolean
  conditions cleanly instead of writing redundant `as` casts. Keep mutable shared
  properties copied to a local `val` before checking nullability or type.

## Generics, Variance, And `reified`

- **Use declaration-site variance (`out T` producer, `in T` consumer):** Prefer
  `interface Converter<in I, out O>` over repeating use-site projections at every caller.
- **Avoid unchecked casts (`as T`) on erased generics:** Use `inline fun <reified T>`
  when runtime type tokens (`KClass<T>`, `serializer<T>()`, JSON decoding) are genuinely
  needed, keeping inline functions small to avoid bytecode bloat.
- **Explicit return types on public APIs:** Always annotate return types on public
  functions, overridden public methods, and non-obvious expressions even when `explicitApi()`
  is not enabled.

## Context Parameters (Kotlin 2.4+)

Context parameters stabilized in **Kotlin 2.4+** (confirm the module's Kotlin version
before adopting; Android modules pinned to Kotlin 2.2 floors cannot use stable context
parameters yet):

- Use `context(logger: Logger)` or `context(tx: TransactionScope)` for narrow,
  cross-cutting ambient capabilities (transactions, structured logging, error raising)
  where threading a parameter through 5+ internal helper calls adds noise.
- Never replace primary constructor dependency injection (repositories, HTTP clients,
  services) with context parameters — hidden ambient dependencies obscure object graphs
  and complicate testing.
- Prefer explicit named parameters (`context(scope: Raise<DomainError>)`) over anonymous
  `context(_: ...)` unless the capability is only forwarded to nested calls.
