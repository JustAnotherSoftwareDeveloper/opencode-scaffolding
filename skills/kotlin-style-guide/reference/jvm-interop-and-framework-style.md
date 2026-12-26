# JVM Interop And Framework Style

Branch-specific Kotlin style rules for Enterprise JVM services, Spring Boot 4,
Hibernate/JPA, and Kotlin libraries consumed by Java callers.

## Java Interop And JSpecify Nullability

- **Honor JSpecify (`@NullMarked` / `@Nullable`) from Java libraries:** With
  `-Xjspecify-annotations=strict`, Kotlin 2.x maps Spring Framework 7 / Spring Boot 4
  JSpecify contracts directly to Kotlin non-null and nullable types without wrapper noise.
- **Annotate Kotlin APIs intentionally when Java callers exist:**
  - `@JvmStatic` on companion factories/constants Java callers invoke as `Foo.create()`.
  - `@JvmOverloads` only on constructors/functions with trailing defaults that Java truly
    calls (avoid on functions where intermediate parameters change frequently).
  - `@JvmName("...")` to resolve JVM erasure clashes or rename top-level/extension files
    cleanly (`@file:JvmName("OrderParsers")`).
  - `@JvmField` only on immutable constants or framework-required public fields — avoid
    exposing mutable backing fields directly.
- **Avoid leaking Kotlin-only constructs into Java-facing public APIs:** Do not require
  Java callers to pass `suspend` functions, `reified` generics, or `@JvmInline value class`
  parameters unless a Java-friendly overload or bridge is explicitly provided.

## Hibernate / JPA Entity Style In Kotlin

Hibernate instantiates entities via reflection and generates lazy-loading subclasses —
treat JPA entities differently from immutable domain models:

- **Never declare `@Entity` as a `data class`.** Generated `equals`/`hashCode` compare
  mutable fields and trigger lazy proxies, and generated `toString()` causes N+1 queries
  or `LazyInitializationException`.
- **Use regular `class` entities with `kotlin-jpa`** (which supplies `no-arg` and
  `all-open` for `@Entity`, `@Embeddable`, and `@MappedSuperclass`):

```kotlin
@Entity
@Table(name = "orders")
class OrderEntity(
    @Id
    @Column(nullable = false, updatable = false)
    val id: UUID,
    @Column(nullable = false)
    var status: OrderStatus,
) {
    override fun equals(other: Any?): Boolean {
        if (this === other) return true
        if (other == null) return false
        val otherClass = org.hibernate.Hibernate.getClass(other)
        if (org.hibernate.Hibernate.getClass(this) != otherClass) return false
        other as OrderEntity
        return id == other.id
    }

    override fun hashCode(): Int = org.hibernate.Hibernate.getClass(this).hashCode()

    override fun toString(): String = "OrderEntity(id=$id, status=$status)"
}
```

- Prefer client/application-generated UUIDs or natural business keys over database-assigned
  nullable `var id: Long? = null` so `equals`/`hashCode` remain stable before and after
  `persist()`. When surrogate DB IDs are used, guard `id != null && id == other.id` and
  return a constant class-based `hashCode()`.
- Mark `@ManyToOne` and `@OneToOne` explicitly `fetch = FetchType.LAZY` and map entities
  to immutable domain `data class`es before crossing service/API boundaries.

## Structured Logging (`SLF4J` / `kotlin-logging`)

- Prefer `io.github.oshai:kotlin-logging-jvm` (lazy lambda evaluation over SLF4J 2.x) or
  SLF4J 2.x fluent API (`logger.atInfo().addKeyValue("orderId", id).log("Order placed")`).
- Declare loggers as `private val logger = KotlinLogging.logger {}` (top-level or
  private companion) — never concatenate strings eagerly inside `logger.debug("..." + x)`
  and never log secrets, bearer tokens, or raw PII.
