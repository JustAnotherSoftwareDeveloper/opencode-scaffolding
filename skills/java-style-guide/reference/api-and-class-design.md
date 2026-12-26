# API And Class Design

Design cohesive classes, safe constructors, clean object contracts, and binary-compatible
public APIs that evolve across years of enterprise maintenance without breaking callers.

## Composition Over Inheritance And Fragile Base Classes

- **Compose collaborators via interfaces and `private final` fields** instead of
  subclassing concrete implementation classes. Subclassing couples callers to superclass
  self-use details (`HashSet.addAll` calling `add`), causing subtle double-counting or
  broken invariants when the base class evolves.
- **Mark concrete non-entity classes `final` by default.** When a class is explicitly
  designed for inheritance, keep its overridable surface narrow and document self-use
  contracts with `@implSpec`.
- **Never invoke overridable methods from constructors** (or from `clone`/`readObject`).
  The subclass constructor has not run yet, so overridden methods observe uninitialized
  fields and throw `NullPointerException` or corrupt state.

## Defensive Copying (Both Ways)

Records and `final` fields guarantee only **shallow immutability**. Protect internal
invariants against caller aliasing on **both entry and exit**:

- **On input:** Copy mutable caller arguments (`List.copyOf(items)`, `Map.copyOf(attrs)`,
  `bytes.clone()`) *before* validating their invariants (guards against TOCTOU mutation on
  another thread).
- **On output:** Return truly immutable collections (`List.copyOf` / `List.of`) or copies
  of mutable arrays (`bytes.clone()`). Remember that `Collections.unmodifiableList(list)`
  is only a read-only *view* — mutating the backing list still mutates what callers see.

## Constructors, Static Factories, Builders, And `JEP 513`

- **Static factory methods (`Money.ofMinorUnits(...)`, `InvoiceId.parse(...)`):** Prefer
  over overloaded constructors when the method name clarifies units, parsing, or caching.
- **Builders for 4+ parameters or repeated types:** Replace telescoping constructors
  (especially consecutive `String` or `boolean` arguments) with a typed Builder or
  dedicated parameter `record`.
- **Flexible Constructor Bodies (Java 25 `JEP 513`):** Validate and normalize arguments
  *before* invoking `super(...)` or `this(...)` so invalid inputs fail fast before
  allocating or partially initializing superclass state.

## Method Signatures, Varargs, And Overloading Hazards

- **Eliminate boolean-flag traps:** Replace opaque boolean parameters
  (`exportReport(id, true, false)`) with a focused two-constant `enum`
  (`IncludeArchived.YES`), separate named methods, or an options `record`.
- **Guard against varargs + primitive-array traps:** `Arrays.asList(new int[]{1, 2, 3})`
  returns a 1-element `List<int[]>`, not a `List<Integer>`. Use `Arrays.stream(arr).boxed().toList()`
  or `IntStream.of(...)`.
- **Avoid confusing overloads at the same arity:** Overloading on related types or
  functional interfaces (`submit(Runnable)` vs. `submit(Callable<T>)`, or `List.remove(int)`
  vs. `List.remove(Object)`) creates ambiguous lambda calls and boxing bugs. Give methods
  distinct names when parameter types overlap or are functionally compatible.
- **Fail fast on preconditions:** Validate public method arguments at entry with
  `Objects.requireNonNull`, `Objects.checkIndex`, or domain checks throwing
  `IllegalArgumentException`/`IllegalStateException` before mutating state.

## Nested Classes: `static` By Default

Always declare member nested classes as `static` (`private static final class Entry`)
unless the nested class genuinely needs access to the enclosing instance's fields. A
non-static inner class silently captures a hidden `this$0` reference to its enclosing
instance, retaining the outer object in memory (a common GC leak in caches, listeners, and
iterators) and complicating serialization. Prefer lambdas or named `static` helper classes
over verbose anonymous inner classes.

## `equals`, `hashCode`, `toString`, `Comparable`, And `Objects`

- **Value objects:** Use `record`s so `equals`, `hashCode`, and `toString` stay consistent
  automatically. Exclude secrets, tokens, and large binary payloads from `toString()`.
- **Hibernate / JPA `@Entity` classes:** Use `instanceof` + getters with a stable natural
  or business key, or the proxy-safe `HibernateProxy` effective-class + non-null ID pattern
  (see `java-architecture-guide -> reference/databases-and-migrations.md`). Never use
  `getClass() == o.getClass()` (breaks Hibernate lazy proxies), mutable fields, or Lombok
  `@Data` on entities.
- **`Comparable` and `Comparator`:**
  - Build comparators fluently with `Comparator.comparing(Order::createdAt).thenComparing(Order::id)`
    and handle nullable keys explicitly via `Comparator.nullsLast(...)`.
  - Compare numbers with `Integer.compare(a, b)` / `Long.compare(a, b)` — never `a - b`,
    which overflows on `Integer.MIN_VALUE`.
  - Keep `compareTo` consistent with `equals`. Remember that `TreeSet`/`TreeMap` judge
    equality by `compareTo == 0` while `HashSet`/`HashMap` use `equals` (for example,
    `BigDecimal("1.0")` and `BigDecimal("1.00")` collapse in a `TreeSet` but stay distinct
    in a `HashSet`).
- **Hot-path `Objects.hash(...)` awareness:** `Objects.hash(a, b, c)` allocates a varargs
  `Object[]` and boxes primitives on every call. Fine for cold paths; in hot value types,
  use a `record` (which generates allocation-free `ObjectMethods.bootstrap` `hashCode`) or
  an explicit `31 * result + ...` calculation.

## JLS Ch. 13 Binary Compatibility And `Serializable` Avoidance

For published libraries and cross-module public APIs:

- **Binary vs. source compatibility:** Changing a `public`/`protected` method signature,
  return type, field type, or superclass breaks compiled consumers with
  `NoSuchMethodError` or `IncompatibleClassChangeError` even if source callers would
  recompile. Keep public surfaces narrow and `final`, and signal planned removals with
  `@Deprecated(since = "2.1", forRemoval = true)`.
- **Avoid `java.io.Serializable`:** Implementing `Serializable` freezes private field
  names and types as an indefinite wire contract, bypasses constructors/invariants, and
  exposes deserialization gadget attack surfaces. Use explicit Jackson JSON, Protobuf, or
  Avro codecs instead. When a framework forces `Serializable`, declare an explicit
  `private static final long serialVersionUID = 1L;`, mark non-portable fields
  `transient`, and validate invariants inside `readObject`.

## Reflection, Proxies, And Custom Annotations

- Prefer compile-time interfaces and `ServiceLoader` SPI over runtime reflection.
- Never call `setAccessible(true)` on JDK internal classes (blocked by strong JPMS
  encapsulation on Java 17+). When framework-level dynamic dispatch is unavoidable on hot
  paths, prefer `MethodHandles` and `ClassValue` over repeated `Method.invoke`.
- Declare explicit `@Retention(RetentionPolicy.RUNTIME)` (or `CLASS`/`SOURCE`) and tight
  `@Target(...)` on every custom annotation so metadata is neither silently dropped at
  compile time nor misapplied to invalid declarations.

## Lombok Brownfield Guardrails

Skip Lombok in greenfield Java 21/25 projects (`record`s and sealed types cover its main
value without fighting Error Prone, NullAway, or JPMS). In brownfield repositories that
already depend on Lombok:

- Keep `@Data`, `@EqualsAndHashCode`, and `@ToString` (with lazy relations) off JPA
  `@Entity` classes.
- Avoid `@SneakyThrows` (conceals checked exceptions from callers and compilers) and pair
  `@Builder` on JPA entities with `@AllArgsConstructor(access = AccessLevel.PACKAGE)` plus
  a `protected` no-arg constructor.
- Enable `lombok.addLombokGeneratedAnnotation = true` in `lombok.config` so JaCoCo excludes
  generated boilerplate accurately.
