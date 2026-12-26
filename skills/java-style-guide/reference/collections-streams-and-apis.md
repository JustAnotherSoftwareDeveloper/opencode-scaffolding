# Collections, Streams, And APIs

Write predictable collection pipelines, clean object contracts, and binary-compatible
public APIs that survive years of enterprise evolution.

## Collection Factories And Null / Mutability Traps

- **`List.of`, `Set.of`, `Map.of`, `List.copyOf`:** Unmodifiable AND **reject `null`
  keys, values, and elements** (`NullPointerException`), and `Set.of`/`Map.of` reject
  duplicate keys (`IllegalArgumentException`).
- **Stream `.toList()` vs. `Collectors.toList()` vs. `Collectors.toUnmodifiableList()`:**
  - `stream.toList()` (Java 16+): unmodifiable, **permits `null` elements** — preferred
    default for read-only results.
  - `Collectors.toUnmodifiableList()`: unmodifiable, rejects `null`.
  - `Collectors.toList()`: makes no mutability guarantee (happens to return `ArrayList`);
    if callers need a mutable list, request `Collectors.toCollection(ArrayList::new)`
    explicitly.
- **Defensive `Collectors.toMap`:** Two-arg `Collectors.toMap(k, v)` throws
  `IllegalStateException` on duplicate keys and `NullPointerException` on null values.
  Always pass a merge function (`(existing, replacement) -> existing`) unless uniqueness
  is guaranteed by a primary key or `.distinct()`, and filter null values first.

## Sequenced Collections, Stream Gatherers, And Loops

- **Sequenced Collections (Java 21+ `JEP 431`):** Replace `list.get(list.size() - 1)` with
  `list.getFirst()`, `list.getLast()`, and `list.reversed()` across `List`, `Deque`,
  `LinkedHashSet`, and `LinkedHashMap`.
- **Stream Gatherers (Java 24/25 `JEP 485`):** Use `Stream.gather(...)` with built-in
  `Gatherers.windowFixed(n)`, `windowSliding(n)`, `fold(...)`, or `scan(...)` for
  stateful intermediate operations rather than mutating external state inside `.peek()` or
  `.forEach()`.
- **When imperative `for-each` loops beat Streams:** Choose a plain loop when handling
  checked exceptions, early returns/breaks, stepping through indices, or mutating local
  accumulators where a stream forces awkward wrapper objects. Never mutate external shared
  state inside a stream pipeline (especially `.parallelStream()`).
- **Text Blocks (`"""`):** Use text blocks for multi-line SQL, JPQL, JSON fixtures, and
  templates instead of `+ "\n"` concatenation chains.

## Constructors, Builders, And Flexible Constructor Bodies

- Replace telescoping constructors (4+ parameters, especially repeated `String`/`boolean`
  types) with static factory methods (`Money.ofMinorUnits(...)`) or a typed Builder.
- **Flexible Constructor Bodies (Java 25 `JEP 513`):** Validate and normalize arguments
  *before* calling `super(...)` or `this(...)` to prevent partially initialized superclass
  objects from escaping on invalid input.

## `equals`, `hashCode`, `toString`, And `Comparable`

- **Value objects:** Use `record`s so `equals`, `hashCode`, and `toString` stay consistent
  automatically. Never include secrets, tokens, or large blobs in `toString()`.
- **Hibernate / JPA `@Entity` classes:** Never use `getClass() == o.getClass()` (breaks
  Hibernate lazy proxies), never use mutable fields, and never generate `equals`/`hashCode`
  with Lombok `@Data`. Use `instanceof` + getters with a stable natural/business key, or
  the proxy-safe `HibernateProxy` effective-class + non-null ID pattern (see
  `java-architecture-guide -> reference/databases-and-migrations.md`).
- **`Comparable`:** Keep `compareTo` consistent with `equals` (especially for `TreeSet`/
  `TreeMap`), and build comparators via `Comparator.comparing(...)` rather than hand-rolled
  subtraction (`a - b` overflows on `Integer.MIN_VALUE`!).

## JLS Ch. 13 Binary Compatibility And The `Serializable` Hazard

For libraries and cross-module public APIs:

- **Binary vs. source compatibility:** Removing or changing a `public`/`protected` method
  signature, field type, or superclass breaks compiled consumers with `NoSuchMethodError`/
  `IncompatibleClassChangeError` even when source callers might still compile. Keep public
  APIs narrow and `final` by default, avoid overloaded methods with overlapping arity/types,
  and mark removals ahead of time with `@Deprecated(since = "2.1", forRemoval = true)`.
- **Avoid `java.io.Serializable`:** Implementing `Serializable` freezes internal field
  layout as a permanent public contract, bypasses constructors/invariants, and creates
  deserialization attack surfaces. Use explicit JSON/Protobuf/Avro codecs instead. If a
  framework forces `Serializable`, declare an explicit `private static final long
  serialVersionUID = 1L;`, mark non-portable fields `transient`, and validate invariants
  in `readObject`.

## Lombok Brownfield Guardrails

Do not introduce Lombok in greenfield Java 21/25 projects (`record`s and sealed types
replace its primary use case without breaking Error Prone/NullAway/JPMS). In brownfield
repositories that already depend on Lombok:

- Never put `@Data`, `@EqualsAndHashCode`, or `@ToString` (with lazy relations) on JPA
  `@Entity` classes.
- Avoid `@SneakyThrows` (hides checked exceptions from callers and compilers) and avoid
  `@Builder` on JPA entities without `@AllArgsConstructor(access = AccessLevel.PACKAGE)`
  and a `protected` no-arg constructor.
- Set `lombok.addLombokGeneratedAnnotation = true` in `lombok.config` so JaCoCo excludes
  generated boilerplate accurately.
