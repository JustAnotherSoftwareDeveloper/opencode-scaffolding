# Data Modeling And Boundaries

Use Kotlin's algebraic types to make invalid states unrepresentable and keep external
serialization schemas decoupled from internal domain models.

## `data class` Discipline

- Use `data class` for immutable value carriers and DTOs with `val` properties only —
  mutable `var` properties in a `data class` corrupt `HashMap`/`HashSet` membership and
  Compose state snapshots.
- **Enforce invariants at construction:** Validate preconditions in `init { require(...) }`
  or expose a `private constructor` with a companion factory. When using a private
  constructor, ensure `-Xconsistent-data-class-copy-visibility` is enabled (or annotate
  `@ConsistentCopyVisibility`) so generated `copy(...)` cannot bypass validation.
- **Never use `data class` for JPA `@Entity` classes** or types containing `ByteArray`/
  `Array` properties without overriding `equals`/`hashCode` (`Array` uses reference
  equality). Use `data object` (Kotlin 1.9+) for singleton sealed states so `toString()`,
  `equals()`, and `hashCode()` stay clean.

## Sealed Hierarchies And Exhaustive `when`

- Prefer `sealed interface` (or `sealed class` when shared state/constructor logic is
  needed) over boolean flags, nullable sibling fields, or stringly-typed status codes:

```kotlin
sealed interface CheckoutState {
    data object Idle : CheckoutState
    data object Submitting : CheckoutState
    data class Succeeded(val orderId: OrderId) : CheckoutState
    data class Failed(val reason: CheckoutError) : CheckoutState
}
```

- **Omit `else ->` on exhaustive `when` expressions** over `sealed` types and `enum`s so
  K2 flags missing branches at compile time whenever a new variant is added.

## Value Classes (`@JvmInline value class`)

- Wrap domain identifiers (`OrderId`, `UserId`, `Email`) and units in `@JvmInline value
  class` to prevent parameter swaps with near-zero runtime allocation in Kotlin call sites.
- Be aware of JVM boxing boundaries: value classes box when nullable (`OrderId?`), used
  as generic type arguments (`List<OrderId>`), or cast to an interface, and are name-mangled
  when exposed to Java callers (use `@JvmName` only when Java callers genuinely need
  direct invocation).

## Time, Money, And Serialization Edges

- **Time (`kotlin.time.Instant` / `Clock` on Kotlin 2.3+):** Prefer `kotlin.time.Instant`,
  `kotlin.time.Duration`, and an injected `kotlin.time.Clock` on Kotlin 2.3+ modules
  (or `java.time.Instant` / `java.time.Clock` in JVM-only Spring/JDBC modules whose APIs
  expect `java.time` natively; avoid mixing both in the same public API without clear
  conversion helpers). Never use legacy `java.util.Date` or `SimpleDateFormat`.
- **Money:** Represent monetary amounts with `BigDecimal` (constructed from `String` or
  scaled `Long` minor units, never `Double`) paired with an explicit currency code, or an
  integer minor-units value class (`Cents`). Compare numeric `BigDecimal` values with
  `compareTo(...) == 0`, not `==` (which compares scale: `1.0 != 1.00`).
- **DTO vs. Domain separation:** Annotate external wire DTOs with `@Serializable` and
  explicit `@SerialName("snake_case")` rather than coupling domain classes directly to
  JSON field names or database table columns. Configure `Json { ignoreUnknownKeys = true;
  explicitNulls = false }` deliberately at the serialization boundary.
