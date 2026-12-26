# Anti-LLM-Slop Patterns

Contrastive catalog of 20 recurring LLM-generated Kotlin and Android anti-patterns.
Reject these during authoring and code review.

## 1. Swallowing `CancellationException` Via `runCatching` Or Broad `catch`

- **Reject:** `suspend fun load() = runCatching { api.get() }` or `catch (e: Exception)`
  returning `null` without rethrowing `CancellationException`.
- **Replace with:** Explicit `catch (e: CancellationException) { throw e }` before
  catching domain/I/O exceptions, or a verified `suspendRunCatching` helper.

## 2. Using `data class` For JPA `@Entity` Classes

- **Reject:** `@Entity data class OrderEntity(@Id val id: Long?, var status: String)`
  (breaks Hibernate lazy proxies, generates `equals`/`hashCode` over mutable/lazy fields,
  and triggers N+1 queries in `toString()`).
- **Replace with:** Regular `class` entities with `kotlin-jpa`, explicit proxy-safe
  `equals`/`hashCode`, and custom `toString()` excluding lazy associations.

## 3. Applying `org.jetbrains.kotlin.android` On AGP 9.0+ Modules

- **Reject:** Adding `id("org.jetbrains.kotlin.android")` in new AGP 9.0+ `com.android.application`
  or `com.android.library` modules.
- **Replace with:** AGP 9.0+ built-in Kotlin and `kotlin { compilerOptions { ... } }`
  (load `kotlin-tooling-guide` and see
  `kotlin-tooling-guide -> reference/android-agp-ksp-and-compose-compiler.md`).

## 4. Using Legacy Exposed `0.x` Imports On Exposed `1.x`

- **Reject:** `import org.jetbrains.exposed.sql.*` in a greenfield Exposed `1.x` project.
- **Replace with:** Versioned `1.x` imports (`org.jetbrains.exposed.v1.core.*`,
  `org.jetbrains.exposed.v1.jdbc.*`, `org.jetbrains.exposed.v1.r2dbc.*`).

## 5. Clikt 4 Constructor Params Or Missing Clikt 5 Extension Imports

- **Reject:** `class Cli : CliktCommand(help = "...")` or calling `Cli().main(args)`
  without importing `com.github.ajalt.clikt.core.main` on Clikt 5.x.
- **Replace with:** `override fun help(context: Context) = "..."` and explicit
  `import com.github.ajalt.clikt.core.main`.

## 6. `GlobalScope.launch` And Production `runBlocking`

- **Reject:** `GlobalScope.launch { sync() }` or `runBlocking { repo.load() }` inside
  request handlers, `ViewModel`s, or `suspend` functions.
- **Replace with:** Lifecycle-owned scopes (`viewModelScope`, `coroutineScope`, injected
  application scope) and end-to-end `suspend` chains.

## 7. Unsealed Java Platform Types (`T!`) And Casual `!!`

- **Reject:** Returning unannotated Java calls without explicit return types (`fun hdr(r)
  = r.getHeader("X")`) or scattering `user!!.email!!`.
- **Replace with:** Explicit nullable types at Java boundaries (`: String?`) and safe
  calls, Elvis, or `requireNotNull(value) { "context" }`.

## 8. Hardcoding `Dispatchers.IO` / `Dispatchers.Main` Inside Classes

- **Reject:** `withContext(Dispatchers.IO) { ... }` baked directly inside repositories or
  `ViewModel`s with no way to override in unit tests.
- **Replace with:** Constructor-injected `CoroutineDispatcher` parameters.

## 9. Collecting `StateFlow` With `collectAsState()` In Android Compose

- **Reject:** `val state by viewModel.uiState.collectAsState()` (keeps upstream flows
  active while the Android app is in the background, wasting battery and leaking work).
- **Replace with:** `val state by viewModel.uiState.collectAsStateWithLifecycle()`.

## 10. Non-Atomic `MutableStateFlow` Updates

- **Reject:** `_uiState.value = _uiState.value.copy(loading = true)` (lost updates under
  concurrent coroutines).
- **Replace with:** `_uiState.update { it.copy(loading = true) }`.

## 11. `?.let { ... } ?: run { ... }` Null-Fallthrough Traps

- **Reject:** `user?.let { it.nickname } ?: run { logMissing() }` (runs the fallback
  whenever `nickname` is `null`, not only when `user` is `null`).
- **Replace with:** Plain `if (user != null) ... else ...`.

## 12. Passing `ViewModel` Or `Context` Deep Into Composable Components

- **Reject:** `fun OrderRow(viewModel: OrdersViewModel, context: Context)` (breaks
  previews, tightens coupling, and prevents reuse).
- **Replace with:** Hoist immutable state and event lambdas (`order: OrderUiModel, onClick:
  () -> Unit`) into leaf `@Composable`s; inject `ViewModel` only at the screen route.

## 13. Side Effects Directly In Composition Body

- **Reject:** Launching coroutines, mutating state, or logging analytics directly inside
  a `@Composable` body (re-runs on every recomposition).
- **Replace with:** `LaunchedEffect`, `DisposableEffect`, `rememberCoroutineScope`, or
  `ViewModel` event callbacks.

## 14. Missing `Modifier` Default Or Misordered `Modifier` Parameter

- **Reject:** `fun PriceTag(modifier: Modifier, amount: String)` or omitting `Modifier` on
  public UI components.
- **Replace with:** `fun PriceTag(amount: String, modifier: Modifier = Modifier)` as the
  first optional parameter, applied once to the root layout.

## 15. `else ->` Defeating Exhaustive Sealed `when`

- **Reject:** Adding `else -> Unit` on a `when (state)` over a `sealed interface`.
- **Replace with:** Enumerate every branch explicitly so K2 catches newly added variants.

## 16. Private-Constructor `data class` Without Consistent Copy Visibility

- **Reject:** `data class Email private constructor(val value: String)` without
  `-Xconsistent-data-class-copy-visibility` (exposes public `copy()` bypassing `init`).
- **Replace with:** Enable `-Xconsistent-data-class-copy-visibility` (or use `@JvmInline
  value class` / regular class with validated factory).

## 17. Using `KAPT` Where `KSP2` Exists

- **Reject:** Applying `kotlin("kapt")` for Room, Hilt, or Moshi in modern Android builds.
- **Replace with:** `com.google.devtools.ksp` (`ksp(...)`) for fast K2-native codegen
  (load `kotlin-tooling-guide` and see
  `kotlin-tooling-guide -> reference/android-agp-ksp-and-compose-compiler.md`).

## 18. Storing Secrets Or Large Objects In `SharedPreferences` Or `SavedStateHandle`

- **Reject:** Writing tokens to plain `SharedPreferences` or stuffing full lists into
  Android `Bundle`/`SavedStateHandle` (causes `TransactionTooLargeException`).
- **Replace with:** DataStore + Android Keystore for persistent sensitive preferences;
  store only lightweight IDs/filter keys in `SavedStateHandle` and reload from Room/repo.

## 19. Floating-Point Money, `BigDecimal ==`, And Locale-Dependent Casing

- **Reject:** `val total: Double = price * tax`, `amountA == amountB` on `BigDecimal`, or
  `code.lowercase()` without `Locale.ROOT`.
- **Replace with:** `BigDecimal("0.10")` / minor-unit value classes, `compareTo(...) == 0`,
  and `code.lowercase(Locale.ROOT)`.

## 20. `Thread.sleep`, Relaxed `MockK` Sprawl, And `UnconfinedTestDispatcher` Everywhere

- **Reject:** `Thread.sleep(500)` in coroutine tests, `mockk<OrderRepository>(relaxed = true)`,
  or defaulting every test to `UnconfinedTestDispatcher` (which runs coroutines eagerly
  and masks intermediate `Loading` states and scheduling races).
- **Replace with:** `runTest` + `StandardTestDispatcher`, Cash App `Turbine`, injected
  fake `Clock`, and handwritten in-memory fakes.
