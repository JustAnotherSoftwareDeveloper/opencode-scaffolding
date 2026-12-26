# Generics, Nullability, And Types

Use Java's static type system paired with **JSpecify 1.0** and **NullAway** to eliminate
`NullPointerException`s and unsafe casts at compile time without sacrificing readability.

## JSpecify 1.0 Nullability Annotations

Standardize on `org.jspecify.annotations` (`@NullMarked`, `@Nullable`, `@NullUnmarked`)
instead of legacy JSR-305 (`javax.annotation.Nullable`), JetBrains, or Spring-specific
annotations. Both Spring Framework 7 / Spring Boot 4 and JUnit 6 adopt JSpecify natively.

- Apply `@NullMarked` in `package-info.java` so every unannotated type use defaults to
  non-null. Annotate only genuinely nullable types with `@Nullable`.
- **Type-use placement matters (JLS §9.7.4):** JSpecify `@Nullable` is a `TYPE_USE`
  annotation. Place it directly before the simple type name, never before modifiers or
  package qualifiers:
  - `@Nullable String name` — nullable `String`
  - `List<@Nullable String>` — non-null list that may hold null elements
  - `@Nullable List<String>` — nullable list holding non-null elements
  - `String @Nullable []` — nullable array of non-null `String`s (whereas
    `@Nullable String[]` is a non-null array of nullable `String`s!)
  - `Outer.@Nullable Inner` — nullable nested type
- Use `@NullUnmarked` only as a narrow escape hatch when interacting with legacy
  unannotated code during incremental brownfield adoption.

## Local Variable Type Inference (`var`) Guidelines

Apply Stuart Marks's OpenJDK `var` style guidelines — **readability without an IDE** is
the deciding criterion:

- **Use `var` when the initializer makes the type obvious** or eliminates noisy redundant
  generics:
  ```java
  var invoices = new ArrayList<Invoice>();
  var byStatus = new EnumMap<OrderStatus, List<Order>>(OrderStatus.class);
  try (var reader = Files.newBufferedReader(path, StandardCharsets.UTF_8)) { ... }
  ```
- **Use `var` to break long intermediate Stream/Gatherer pipelines** into named local
  steps instead of writing giant nested generic types.
- **Use explicit types when the right-hand side obscures the resulting type**, especially
  for complex terminal collectors (`Map<String, List<Order>> ordersByTenant = ...`),
  numeric literals where `int` vs. `long`/`double` matters, or diamond expressions
  (`var list = new ArrayList<>()` silently infers `ArrayList<Object>`!).
- Choose descriptive variable names when using `var` (`var customerLookup`, never
  `var res` or `var data`).

## Generics And PECS Variance

- **PECS (Producer `extends`, Consumer `super`):** Accept `Collection<? extends T>` when
  only reading elements and `Collection<? super T>` when only inserting elements. Never
  use wildcard types as method return types — they force wildcard noise onto every caller.
- **Zero raw types:** Never write raw `List`, `Map`, or `Class`; use `List<?>` or
  `Class<?>` when the type parameter is genuinely unknown.
- **Arrays vs. Lists and `@SafeVarargs`:** Prefer `List<T>` over arrays for generic types
  (arrays are covariant and reified; generics are invariant and erased). Annotate `final`
  or `static` generic varargs methods with `@SafeVarargs` only after verifying the varargs
  array is neither stored nor exposed to callers.
- Narrow `@SuppressWarnings("unchecked")` to the single smallest declaration or local
  variable and add a one-line comment explaining why the cast is sound.

## Pattern Matching, Unnamed Variables, And `@Override`

- Use pattern matching for `instanceof` (`if (event instanceof PaymentFailed(var id, var code))`)
  and `switch` with `when` guards instead of manual cast ladders.
- On Java 22+, replace ignored catch parameters, lambda parameters, and unused record
  pattern components with the unnamed variable `_` (`catch (NumberFormatException _)`,
  `case Settled(var txId, _)`).
- Place `@Override` on every overriding method and interface implementation so accidental
  signature drift fails compilation immediately.
