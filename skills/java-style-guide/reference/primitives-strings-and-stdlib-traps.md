# Primitives, Strings, And Stdlib Traps

Avoid subtle JVM and standard-library landmines around wrapper boxing, integer overflow,
regex compilation, locale-dependent casing, Unicode indexing, and legacy networking or
randomness APIs.

## Primitives, Wrapper Caching, And Unboxing NPEs

- **Compare wrapper objects with `.equals()` or `compareTo()`, never `==`:** Java caches
  `Integer` and `Long` instances only in `[-128, 127]` by default. Code comparing
  `Integer a == b` passes unit tests with small IDs and fails silently in production once
  values exceed `127`.
- **Prefer primitives in hot paths and domain math:** Use `int`, `long`, `double`, and
  primitive streams (`IntStream`, `LongStream`, `DoubleStream`) when nullability is not
  needed; reserve boxed wrappers (`Integer`, `Long`) for generics and genuinely `@Nullable`
  slots.
- **Guard against implicit unboxing `NullPointerException`:** Java's ternary operator
  (`cond ? nullableInteger : 0`) unboxes `nullableInteger` to `int` because the other
  branch is primitive, throwing `NullPointerException` when null. Normalize null explicitly
  first (`Objects.requireNonNullElse(nullableInteger, 0)`).

## Integer Overflow And Floating-Point Traps

- **`Math.abs(Integer.MIN_VALUE)` returns a negative number:** Both `Math.abs(Integer.MIN_VALUE)`
  and `Math.abs(Long.MIN_VALUE)` overflow silently back to `MIN_VALUE`. Use
  `Math.absExact(...)` when overflow should fail fast, or mask hash codes to non-negative
  bucket indices with `hash & 0x7fffffff` (`Math.floorMod(hash, buckets)` is also safe for
  all `int` values, including `MIN_VALUE`).
- **Use exact arithmetic for bounds, sizes, and financial counters:** Use
  `Math.addExact`, `Math.multiplyExact`, and `Math.toIntExact` where silent wraparound
  could cause security or billing bugs.
- **Compare floating-point values carefully:** `Double.NaN == Double.NaN` is `false` and
  `-0.0 == 0.0` is `true`, whereas `Double.compare(a, b)` defines a total order matching
  `Double.equals`. Use `BigDecimal` (or integer minor units) for money — see
  [Data Modeling And Boundaries](data-modeling-and-boundaries.md).

## Strings, Regexes, And Text Blocks

- **Precompile regexes as `private static final Pattern`:** `String.matches(regex)`,
  `String.replaceAll(regex, repl)`, and `String.split(regex)` (for non-trivial regexes)
  compile the pattern on every call. Compile once in a static constant and reuse
  `PATTERN.matcher(input)`.
- **Watch `String.split(regex)` trailing-empty stripping:** One-arg `split(",")` silently
  discards trailing empty strings (`"a,b,,".split(",")` yields length `2`). Pass `-1`
  (`line.split(",", -1)`) when preserving empty trailing columns in CSV/TSV or protocol
  lines.
- **Escape dynamic inputs into regexes:** Wrap untrusted literal search terms with
  `Pattern.quote(literal)` and dynamic replacement strings with
  `Matcher.quoteReplacement(replacement)` so `$` or `\` characters do not trigger group
  references or `IllegalArgumentException`.
- **String concatenation (`+`) vs. `StringBuilder`:** Outside loops, write normal `+`
  concatenation (since Java 9, `javac` compiles `+` via `invokedynamic`
  `StringConcatFactory`, which is faster and cleaner than manual `StringBuilder`). Inside
  loops, accumulate with `StringBuilder` or `String.join` / `Collectors.joining(...)` so
  each iteration does not allocate a new `String` copy.
- **Text blocks (`"""`):** Use text blocks for multi-line SQL, JPQL, JSON fixtures, and
  templates instead of `+ "\n"` chains. Place the opening `"""` on its own line (after the
  assignment or return) and align the closing `"""` cleanly to control incidental
  indentation.
- **Formatting with explicit locale:** Remember that `String.formatted(args...)` uses the
  JVM default locale just like `String.format(fmt, args...)`. For machine-facing numbers
  or protocols, pass `Locale.ROOT` explicitly: `String.format(Locale.ROOT, "%.2f", val)`.

## Locale-Independent Casing (`Locale.ROOT`)

Pass `Locale.ROOT` to `String.toLowerCase(Locale.ROOT)`, `String.toUpperCase(Locale.ROOT)`,
and `String.format(Locale.ROOT, ...)` for every machine-facing string (HTTP headers,
protocol keys, enum parsing, SQL identifiers, cache keys). No-arg casing uses the JVM
default locale and breaks under Turkish (`tr_TR`) JVMs where `"TITLE".toLowerCase()`
produces `"tıtle"` and `"id".toUpperCase()` produces `"İD"`. Use an explicit user
`Locale` only when formatting localized UI text.

## UTF-16 `char` vs. Unicode Code Points

Java `String.length()` and `charAt(i)` count UTF-16 code units, not Unicode characters or
grapheme clusters. Supplementary characters (emoji, CJK extensions) occupy two `char`s
(a surrogate pair), so `substring(0, maxLen)` can slice a surrogate pair in half and
produce invalid UTF-8 downstream. When truncating or counting user-visible text, iterate
by `str.codePoints()` or `str.offsetByCodePoints(0, limit)` (or ICU4J `BreakIterator`
for grapheme-exact UI limits).

## Legacy Stdlib Landmines (`URI` vs. `URL`, Randomness)

- **Use `java.net.URI`, never `java.net.URL`, for identity, storage, and parsing:**
  `URL.equals()` and `URL.hashCode()` perform **blocking DNS lookups** to compare host IP
  addresses, making `URL` dangerous in `HashMap`/`HashSet` or tests; `new URL(String)` is
  also deprecated since Java 20. Store and compare `URI`, and call `uri.toURL()` only at
  the boundary of a legacy API that requires `URL`.
- **Choose the right random generator:**
  - **Security tokens, nonces, session IDs, API keys:** Always use `java.security.SecureRandom`
    (never `Random` or `ThreadLocalRandom`).
  - **Non-cryptographic simulation, jitter, or shuffling:** Use `java.util.random.RandomGenerator`
    (injectable interface in Java 17+, e.g., `RandomGenerator.getDefault()` or
    `ThreadLocalRandom.current()`) instead of contended legacy `new java.util.Random()` or
    `Math.random()`.
