# Data Modeling And Boundaries

Apply Brian Goetz's **Data-Oriented Programming (DOP)** principles to domain data and API
boundaries: model data transparently with immutable `record`s and `sealed` hierarchies,
make illegal states unrepresentable, and validate untrusted inputs at system edges.

## Records And Shallow-Immutability Defense

Use `record`s for value objects, DTOs, commands, events, and query projections instead of
hand-written getter/setter POJOs or Lombok `@Value`.

Records are only **shallowly immutable** — a `List` or `Map` component remains mutable if
a caller keeps a reference to the backing collection. Defensively copy collections and
enforce invariants inside a **compact constructor**:

```java
public record Invoice(InvoiceId id, Currency currency, List<LineItem> items) {
    public Invoice {
        Objects.requireNonNull(id, "id");
        Objects.requireNonNull(currency, "currency");
        items = List.copyOf(items); // rejects null list and null elements; truly unmodifiable
        if (items.isEmpty()) {
            throw new IllegalArgumentException("Invoice requires at least one line item");
        }
    }
}
```

Do **not** use `record`s for Hibernate `@Entity` classes (JPA requires mutable proxied
entities with a no-arg constructor); use `record`s freely for JPA DTO projections and API
boundaries.

## Sealed Hierarchies And Exhaustive `switch`

Model finite domain states and outcomes as a `sealed interface` with nested `record`
variants. Process them with pattern-matching `switch` expressions **without a `default`
branch** so the compiler flags every call site when a new variant is added:

```java
public sealed interface PaymentOutcome {
    record Settled(String transactionId, Instant settledAt) implements PaymentOutcome {}
    record Declined(String reasonCode) implements PaymentOutcome {}
    record PendingRetry(Instant nextAttemptAt) implements PaymentOutcome {}
}

String summary = switch (outcome) {
    case PaymentOutcome.Settled(var txId, _) -> "settled:" + txId;
    case PaymentOutcome.Declined(var code) -> "declined:" + code;
    case PaymentOutcome.PendingRetry(var at) -> "retry:" + at;
};
```

## Enums, `EnumSet`, And `EnumMap`

- Use `enum` for closed compile-time constants; attach behavior or codes as `private final`
  fields instead of switching on `ordinal()`. Never persist `EnumType.ORDINAL` in a
  database (reordering constants silently corrupts stored rows; use `EnumType.STRING` or
  an explicit stable code column).
- Prefer `EnumSet` over `HashSet<MyEnum>` (bit-vector backed) and `EnumMap` over
  `HashMap<MyEnum, V>` (flat array backed) for zero boxing and `O(1)` lookup.

## `Optional` Discipline

`Optional<T>` is strictly a **single-value method return type** signaling intentional
absence to callers:

- **Never** use `Optional` for class fields, record components, method parameters, or
  collection elements (`List<Optional<T>>`). Use JSpecify `@Nullable` for nullable fields
  and parameters, and return empty collections (`List.of()`) instead of `Optional<List<T>>`.
- **Never** call `.get()` directly; use `.orElseThrow(...)`, `.orElse(...)`, `.orElseGet(...)`
  (lazy supplier for non-trivial defaults), or `.map(...)`/`.flatMap(...)`.
- For primitive streams/returns, use `OptionalInt`, `OptionalLong`, or `OptionalDouble`.

## Money, Time, And `Locale.ROOT`

- **Money:** Use `BigDecimal` (or integer minor units + `Currency`) — never `float` or
  `double`. Always construct from `String` (`new BigDecimal("19.99")`) or
  `BigDecimal.valueOf(long)`, never `new BigDecimal(0.1)` (captures IEEE-754 binary noise).
  Always pass an explicit `RoundingMode` (e.g., `RoundingMode.HALF_EVEN`) on division, and
  compare numeric equality with `a.compareTo(b) == 0` because `BigDecimal.equals` treats
  `1.0` and `1.00` as unequal.
- **Time:** Use `java.time` (`Instant` for timestamps, `ZonedDateTime`/`OffsetDateTime`
  for zoned instants, `LocalDate` for calendar dates, `Duration`/`Period` for spans).
  Inject `java.time.Clock` into services instead of calling `Instant.now()` directly. Ban
  legacy `java.util.Date`, `Calendar`, and non-thread-safe `SimpleDateFormat`.
- **Locale-independent casing and formatting (`Locale.ROOT`):** Always pass `Locale.ROOT`
  to `String.toLowerCase(Locale.ROOT)`, `toUpperCase(Locale.ROOT)`, and
  `String.format(Locale.ROOT, ...)` for machine-facing strings (protocol keys, HTTP
  headers, enum lookups, SQL identifiers). No-arg casing uses the JVM default locale and
  breaks under Turkish (`tr_TR`) locales (`"TITLE".toLowerCase()` → `"tıtle"`).

## Boundary Validation And Jackson 3 vs. 2 DTOs

- Keep transport DTOs separate from domain models and JPA `@Entity` classes; annotate
  inbound request `record`s with Jakarta Bean Validation (`@NotBlank`, `@Size`, `@Positive`,
  `@Valid`) and convert validated DTOs into domain types at the edge.
- **Jackson 3 (`tools.jackson.*`) vs. Jackson 2 (`com.fasterxml.jackson.*`):** In Spring
  Boot 4 / Jackson 3, core mappers live under `tools.jackson.databind.json.JsonMapper`
  (immutable after build via `JsonMapper.builder()`), while `@JsonProperty` / `@JsonInclude`
  annotations remain in `com.fasterxml.jackson.annotation.*`. Never mix Jackson 2 and
  Jackson 3 customizers silently; match the active project's Jackson line explicitly.
