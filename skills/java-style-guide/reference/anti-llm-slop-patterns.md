# Anti-LLM-Slop Patterns

Contrastive catalog of recurring LLM-generated Java anti-patterns. Reject these during
authoring and code review.

## 1. Anemic Getter/Setter POJOs Or Lombok `@Data` Where `record` Fits

- **Reject:** 60-line mutable DTOs with manual getters/setters/equals, or `@Data` on a
  DTO or JPA `@Entity` (breaks Hibernate proxies and lazy-collection `hashCode`).
- **Replace with:** Immutable `record`s with defensive compact constructors for DTOs and
  value objects; proxy-safe hand-crafted `equals`/`hashCode` for `@Entity` classes.

## 2. `Optional` As Fields, Parameters, Or Collection Elements

- **Reject:** `record User(String id, Optional<String> nickname)` or
  `void find(Optional<String> filter)` or calling `optional.get()` unchecked.
- **Replace with:** JSpecify `@Nullable` for nullable fields/parameters, empty collections
  for multi-value absences, and `Optional<T>` strictly as single-value return types with
  `.orElseThrow()`/`.orElseGet()`.

## 3. Floating-Point Money Or `new BigDecimal(double)`

- **Reject:** `double total = price * 1.0825;` or `new BigDecimal(0.1)` (captures
  `0.10000000000000000555...`) or `a.equals(b)` for numeric `BigDecimal` equality.
- **Replace with:** `new BigDecimal("0.10")` / `BigDecimal.valueOf(long)`, explicit
  `RoundingMode`, and `a.compareTo(b) == 0`.

## 4. Locale-Sensitive Casing (`toLowerCase()` Without `Locale.ROOT`)

- **Reject:** `header.toLowerCase()` or `Status.valueOf(raw.toUpperCase())` (breaks on
  Turkish `tr_TR` JVMs where `'I'` lowercases to `'ı'`).
- **Replace with:** `header.toLowerCase(Locale.ROOT)` and
  `String.format(Locale.ROOT, ...)`.

## 5. `@Autowired` Field Injection And Service-Locator Singletons

- **Reject:** `@Autowired private OrderRepository repo;` (hides dependencies, breaks
  immutability, requires reflection in unit tests).
- **Replace with:** Constructor injection on `private final` fields (Spring needs no
  `@Autowired` on a single constructor).

## 6. Swallowing `InterruptedException` Or Dropping Exception Causes

- **Reject:** `catch (InterruptedException e) { log.error("fail", e); }` or
  `catch (IOException e) { throw new AppException(e.getMessage()); }`.
- **Replace with:** Restore `Thread.currentThread().interrupt()` on `InterruptedException`
  and pass `e` as the causal `Throwable` (`new AppException("context", e)`).

## 7. Unclosed `Files.walk` / `Files.lines` Streams

- **Reject:** `Files.lines(path).filter(...).toList();` (leaks open OS file descriptors
  until GC runs).
- **Replace with:** `try (var lines = Files.lines(path, StandardCharsets.UTF_8)) { ... }`.

## 8. Defensive-Free `Collectors.toMap` And Mutating `.toList()`

- **Reject:** `.collect(Collectors.toMap(User::email, u -> u))` (throws
  `IllegalStateException` on duplicates and NPE on null values) or calling `.add()` on
  `stream.toList()` (throws `UnsupportedOperationException`).
- **Replace with:** Pass a merge function `(a, b) -> a` and filter nulls, or collect into
  `Collectors.toCollection(ArrayList::new)` when mutability is actually required.

## 9. Careless `default:` Defeating Sealed `switch` Exhaustiveness

- **Reject:** Adding `default -> throw new IllegalStateException();` on a `switch` over a
  `sealed interface` (silences compile-time checks when new variants are added).
- **Replace with:** Omit `default` and handle every permitted subtype explicitly.

## 10. Opaque `var` And Legacy `Date` / `SimpleDateFormat`

- **Reject:** `var x = svc.load();` hiding an unclear return structure, or
  `new SimpleDateFormat("yyyy-MM-dd")` (non-thread-safe) and `java.util.Date`.
- **Replace with:** Explicit types when the RHS is ambiguous, and `java.time` (`Instant`,
  `LocalDate`, `DateTimeFormatter`, injected `Clock`).

## 11. Blanket `javax.*` → `jakarta.*` Search-And-Replace

- **Reject:** Globally replacing `javax.` with `jakarta.` (corrupts core JDK `javax.crypto`,
  `javax.sql`, `javax.net`, `javax.security.auth`, and `javax.xml`).
- **Replace with:** Type-aware OpenRewrite recipes (`JavaxMigrationToJakarta`) and
  dependency-tree audits.

## 12. Per-Request `ObjectMapper` Allocation And Jackson 2/3 Mixups

- **Reject:** `new ObjectMapper().readValue(...)` inside a controller/service method, or
  registering a `com.fasterxml.jackson.databind.ObjectMapper` bean expecting Spring Boot
  4's Jackson 3 `tools.jackson.databind.json.JsonMapper` to pick it up.
- **Replace with:** Inject the singleton configured `JsonMapper` (Jackson 3) or
  `ObjectMapper` (Jackson 2 brownfield).

## 13. Hibernate `IDENTITY` Batching Killers And `EAGER` `*ToOne`

- **Reject:** `@GeneratedValue(strategy = GenerationType.IDENTITY)` on high-write Postgres
  entities (disables JDBC batching), default `EAGER` `@ManyToOne`, or `open-in-view=true`.
- **Replace with:** `GenerationType.SEQUENCE` + `allocationSize`, explicit
  `@ManyToOne(fetch = FetchType.LAZY)`, and `spring.jpa.open-in-view=false`.

## 14. Over-Mocked Tests, `@MockBean` On Boot 4, And `Thread.sleep`

- **Reject:** Mocking `EntityManager`/value objects, using removed `@MockBean` on Spring
  Boot 4, or `Thread.sleep(2000)` in async tests.
- **Replace with:** Verified fakes for unit tests, `@MockitoBean` only when necessary,
  Testcontainers 2.0 + `datasource-proxy` for DB/Hibernate, and Awaitility / fixed `Clock`.
