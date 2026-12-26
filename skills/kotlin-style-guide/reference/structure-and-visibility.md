# Structure And Visibility

Kotlin defaults every top-level and member declaration to `public` — deliberately narrow
visibility so modules expose small, stable surfaces.

## Visibility Discipline

- **Default to `internal` or `private`:** Keep repository implementations, HTTP/DB
  mappers, DI bindings, and helper extensions `internal` to their Gradle module or
  `private` to their file. Expose only contracts, domain models, and entry points as
  `public`.
- **Honor `explicitApi()` in libraries:** Every published JVM or Android library module
  should declare explicit visibility modifiers and explicit return types on public
  members so type inference never leaks an internal subtype into the binary ABI.
- **Avoid `object` mutable singletons:** Top-level `object` declarations are fine for
  stateless helpers, `sealed` terminal states (`data object Empty`), and companion
  factories. Never stash mutable caches, `CoroutineScope`s, or `Context` references in an
  `object` — inject stateful collaborators via constructors.

## File And Package Layout

- **Package-by-feature over package-by-layer:** Group cohesive feature types together
  (`com.example.orders`, `com.example.checkout`) rather than scattering one feature across
  global `models/`, `services/`, and `repositories/` packages.
- **Cohesive multi-declaration files:** Kotlin allows multiple small related types (for
  example, a `sealed interface PaymentResult` and its `data class` / `data object`
  variants) in one well-named file. Split into separate files once a file grows past one
  clear conceptual unit or mixes unrelated responsibilities.
- **Directory-package alignment:** Match directory paths to package declarations in
  multi-module projects unless an existing repo omits the root prefix consistently.

## Extension Function Placement

- Place module-wide extensions on a domain type in the same file as that type (or a
  focused `<Type>Extensions.kt` in the same package) when they belong to the public API.
- Keep layer-specific mapping extensions (`OrderEntity.toDomain()`, `Order.toDto()`)
  `internal` or `private` inside the adapter/mapper file that owns the boundary — never
  pollute core domain types with transport or database conversion methods.
- Avoid defining extension functions that shadow member functions (Kotlin always resolves
  the member function silently) or adding generic extensions on `Any`/`String` in public
  scopes.
