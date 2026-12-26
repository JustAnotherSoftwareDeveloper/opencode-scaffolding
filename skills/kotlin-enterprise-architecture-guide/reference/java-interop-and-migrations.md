# Java Interop And Migrations

Modernize mixed Java+Kotlin services and major Kotlin library tracks in small,
verifiable phases without big-bang rewrites.

## Incremental Java-To-Kotlin Adoption

- **Coexist cleanly in the same module:** Place Kotlin code in `src/main/kotlin` alongside
  `src/main/java`. In Maven reactors, ensure `kotlin-maven-plugin` compiles before
  `maven-compiler-plugin` (see `kotlin-tooling-guide -> reference/enterprise-maven-and-plugins.md`).
- **Start at the leaf or new-feature boundary:** Introduce Kotlin first in tests, new
  feature vertical slices, or immutable DTO/domain modules rather than blindly running
  automated Java-to-Kotlin converters over complex legacy classes.
- **Clean up converted code immediately:** Auto-converters emit `!!`, nullable `var`s,
  unsealed platform types, and verbose companion boilerplate. Refactor converted files
  to idiomatic `val`, sealed types, and explicit `@Jvm*` annotations where Java callers
  remain.
- **Add JSpecify `@NullMarked` on remaining Java packages:** Annotating surviving Java
  interfaces with JSpecify (`@NullMarked` / `@Nullable`) eliminates platform types at the
  Kotlin boundary immediately.

## Major Kotlin Ecosystem Upgrade Playbooks

- **Exposed `0.x` → Exposed `1.x`:**
  - Upgrade coordinates to `org.jetbrains.exposed:{exposed-core,exposed-jdbc,exposed-r2dbc,
    exposed-spring-boot4-starter}` (`1.x`) and rewrite `org.jetbrains.exposed.sql.*`
    imports to the versioned `org.jetbrains.exposed.v1.core.*` /
    `org.jetbrains.exposed.v1.jdbc.*` packages.
  - Replace deprecated `newSuspendedTransaction` calls with `withContext(ioDispatcher)
    { transaction(db) { ... } }` or `org.jetbrains.exposed.v1.{jdbc,r2dbc}.transactions.suspendTransaction`,
    audit deprecated DAO/statement overloads, and verify every SQL query against
    Testcontainers before cutting over.
- **Clikt `4.x` → Clikt `5.x`:**
  - Add explicit imports for `com.github.ajalt.clikt.core.main` and `.parse` (plus
    `Context.obj` / `Context.terminal` extension properties).
  - Move constructor parameters (`help`, `invokeWithoutSubcommand`) into overridden
    members (`override fun help(context: Context)`, `override val invokeWithoutSubcommand`).
  - Switch coroutine commands to `SuspendingCliktCommand` (`override suspend fun run()`).
- **Ktor `2.x` → Ktor `3.x`:**
  - Update `kotlinx-io` buffer/source APIs (replacing legacy `ktor-io` `ByteReadPacket`
    patterns), update `testApplication` plugin wiring, and verify `kotlinx.serialization`
    content-negotiation behavior.
- **Spring Boot `3.x` → Spring Boot `4.x` (Kotlin):**
  - Rely on Kotlin 2.1+'s default strict JSpecify enforcement for Spring Framework 7
    nullability contracts (use `-Xnullability-annotations=@org.jspecify.annotations:warning`
    only as a temporary migration override if needed, and keep `-Xjsr305=strict` only for
    remaining legacy JSR-305 APIs).
  - Migrate Jackson 2 (`com.fasterxml.jackson.*`) customizations to Jackson 3
    (`tools.jackson.*`) where adopting Boot 4's default mapper, replace removed
    `@MockBean` with `@MockitoBean`, and verify `kotlin-jpa` + Hibernate 7 entity tests.
- **Kotlin `1.9` / K1 → Kotlin `2.x` (K2):**
  - Migrate deprecated `kotlinOptions` to `compilerOptions`, update KAPT processors to
    KSP2 where available, and resolve stricter K2 smart-cast and visibility diagnostics.
