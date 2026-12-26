# Collections, Sequences, And Stdlib

Kotlin's standard library eliminates most third-party utility libraries, provided you
distinguish read-only views from true immutability and choose eager vs. lazy pipelines
deliberately.

## Read-Only Interfaces vs. Defensive Copies

- Kotlin's `List<T>`, `Set<T>`, and `Map<K, V>` are **read-only views**, not guaranteed
  immutable — a caller holding a backing `MutableList` can still mutate it underneath.
- At trust boundaries (constructor storage, public state emission, Compose UI state),
  snapshot inbound collections with `.toList()` / `.toSet()` / `.toMap()` (or
  `kotlinx.collections.immutable.ImmutableList` when Compose stability metrics require
  immutable collection guarantees).
- Prefer `buildList { ... }`, `buildMap { ... }`, and `buildSet { ... }` over allocating
  a `mutableListOf()` and returning it as a `List`.

## `Iterable` vs. `Sequence`

- **Default to eager `List`/`Iterable` operations** for small collections (< ~1,000
  elements) or single-step transforms (`map`, `filter`, `associateBy`). Sequences add
  lambda/iterator indirection that can be slower than eager lists on tiny collections.
- **Switch to `.asSequence()`** when chaining 3+ transformations over large datasets,
  reading line-by-line streams, or short-circuiting with `.firstOrNull()`, `.any()`, or
  `.take(n)`.
- Never call `.sorted()` early inside a `Sequence` pipeline before filtering — sorting
  buffers the entire sequence into memory.

## Scope Functions (`let`, `apply`, `also`, `run`, `with`)

Use scope functions sparingly and never nest `it`-shadowing blocks:

- `let`: null-safe transform of a non-null local snapshot (`email?.let(::normalizeEmail)`).
- `apply`: configuring a newly constructed mutable object (builders, Android `Intent`/
  `Bundle`, test fixtures) returning the receiver.
- `also`: attaching a clear side effect (logging, metric increment) in a pipeline without
  changing the value.
- `run`: computing a result from an object's configuration/methods (`service.run { ... }`)
  or scoping a local expression block without introducing an outer variable.
- `with`: grouping calls on an existing non-null receiver inside a small block.
- **Avoid `?.let { ... } ?: run { ... }` chains** — if the `let` block returns `null`,
  the `run` fallback executes unexpectedly. Use a plain `if (x != null) ... else ...`.

## Strings, Regex, And Locale Traps

- **Locale-safe casing:** Always pass `Locale.ROOT` for protocol headers, enum lookups,
  and case-insensitive keys (`header.lowercase(Locale.ROOT)`), avoiding Turkish-I bugs
  on `tr_TR` JVMs.
- **Precompiled `Regex`:** Hoist hot-path patterns to `private val ORDER_ID_REGEX = Regex(...)`
  instead of calling `Regex(...)` inside loops or per-request handlers. Escape untrusted
  user strings with `Regex.escape(input)`.
- **Multiline strings:** Use `.trimIndent()` for indented multiline literals (SQL, JSON
  test fixtures) and avoid mixing raw `trimMargin()` prefixes inconsistently.
