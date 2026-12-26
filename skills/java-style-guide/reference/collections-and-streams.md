# Collections And Streams

Write predictable collection pipelines, clean functional lambdas, and safe unmodifiable
collections without mutability or `NullPointerException` surprises.

## Collection Factories, Null Rules, And View vs. Snapshot

- **`List.of`, `Set.of`, `Map.of`, `List.copyOf`, `Set.copyOf`, `Map.copyOf`:** Return
  truly unmodifiable snapshots AND **reject `null` elements, keys, and values**
  (`NullPointerException`). `Set.of` and `Map.of` also throw `IllegalArgumentException` on
  duplicate entries.
- **Snapshot (`List.copyOf`) vs. read-only view (`Collections.unmodifiableList`):**
  `List.copyOf` copies mutable input once and returns an immutable snapshot (no-op if the
  input is already an unmodifiable `List.of` list). `Collections.unmodifiableList(backing)`
  wraps the original list without copying — later mutations to `backing` bleed through to
  callers. Use `List.copyOf` by default unless you intentionally need a live view or must
  permit `null` elements.
- **Stream `.toList()` vs. `Collectors.toList()` vs. `Collectors.toUnmodifiableList()`:**
  - `stream.toList()` (Java 16+): unmodifiable, **permits `null` elements** — default for
    read-only stream outputs.
  - `Collectors.toUnmodifiableList()`: unmodifiable, rejects `null`.
  - `Collectors.toList()`: makes no mutability contract (currently returns `ArrayList`).
    When a caller genuinely requires a mutable list, request
    `Collectors.toCollection(ArrayList::new)` explicitly.
- **Defensive `Collectors.toMap`:** Two-arg `Collectors.toMap(k, v)` throws
  `IllegalStateException` on duplicate keys and `NullPointerException` on null values.
  Pass an explicit merge function (`(existing, replacement) -> existing`) unless key
  uniqueness is guaranteed by a primary key or `.distinct()`, and filter null values first.

## Choosing The Right Collection And Map Idioms

- **Modern data structures over legacy classes:** Use `ArrayDeque` instead of legacy
  synchronized `Stack` or pointer-heavy `LinkedList`; use `ArrayList` as the default
  `List`; use `EnumSet` and `EnumMap` for `enum` keys (compact bit-vector / flat-array
  storage with `O(1)` lookup and zero boxing).
- **Prefer `Map` atomic/concise helpers:** Use `map.getOrDefault(k, fallback)`,
  `map.computeIfAbsent(k, _ -> new ArrayList<>()).add(v)`, and
  `map.merge(k, 1L, Long::sum)` instead of verbose `containsKey` + `get` + `put` branches.
  (For `ConcurrentHashMap` blocking-compute hazards, see
  [Concurrency And Logging Idioms](concurrency-and-logging-idioms.md).)
- **Pre-size collections when the final size is known:** Use `HashMap.newHashMap(expectedSize)`
  and `HashSet.newHashSet(expectedSize)` (Java 19+) instead of `new HashMap<>(expectedSize)`,
  which ignores the `0.75` load factor and still triggers a rehash before reaching
  `expectedSize`.

## Sequenced Collections, Stream Gatherers, And Loops

- **Sequenced Collections (Java 21+ `JEP 431`):** Use `list.getFirst()`, `list.getLast()`,
  and `list.reversed()` across `List`, `Deque`, `LinkedHashSet`, and `LinkedHashMap`
  instead of `list.get(list.size() - 1)` or manual reverse iteration.
- **Stream Gatherers (Java 24/25 `JEP 485`):** Use `Stream.gather(...)` with built-in
  `Gatherers.windowFixed(n)`, `windowSliding(n)`, `fold(...)`, or `scan(...)` for
  stateful intermediate operations instead of mutating external variables inside `.peek()`
  or `.forEach()`.
- **When imperative `for-each` loops beat Streams:** Choose a plain loop when handling
  checked exceptions, early returns or breaks, index-based algorithms, or updating
  multiple local accumulators where a stream forces awkward tuple wrappers.
- **Never mutate external shared state inside a Stream:** Keep stream operations pure.
  Reserve `.forEach(...)` for reporting or final sink actions at the very end of a
  pipeline, never for building lists (`list.add(...)`) where `.toList()` belongs.
- **Avoid `.parallelStream()` by default:** Parallel streams share
  `ForkJoinPool.commonPool()` across the entire JVM, stall under blocking I/O, and add
  splitting overhead that slows down small or linked collections. Use parallel streams
  only for verified CPU-bound workloads on splittable sources (arrays, `ArrayList`,
  `IntStream.range`) backed by a JMH benchmark.

## Functional Interfaces And Lambda Craft

- **Reuse `java.util.function` standard interfaces:** Prefer `Predicate<T>`,
  `Function<T, R>`, `Supplier<T>`, `Consumer<T>`, `BiFunction`, and primitive
  specializations (`IntPredicate`, `ToLongFunction`, `LongBinaryOperator`) over inventing
  redundant custom interfaces. Define a domain `@FunctionalInterface` only when a
  distinct domain name, checked exception contract, or multi-argument clarity justifies it.
- **Keep lambdas short and readable:** Once a lambda exceeds ~3 lines or contains nested
  control flow, extract a descriptive `private` helper method and pass a method reference
  (`orders.stream().map(this::toInvoiceSummary).toList()`).
- **Prefer method references when they clarify intent:** Use `Order::id` or
  `String::isBlank` over `o -> o.id()`; keep an explicit lambda when the parameter name
  adds real domain clarity or avoids an unreadable static-helper reference.
- **Do not use `.peek(...)` for production side effects:** `Stream.peek` is a debugging
  hook and may be elided entirely by stream optimizations (for example, `.count()` can
  short-circuit upstream stages).
