# Dependency Injection

Default greenfield Android apps to **Hilt + KSP2** for compile-time DI integrated with
Android lifecycles; support **Metro** and **Koin** cleanly when the project chooses them.

## Greenfield Default: Hilt + KSP2

- **Always wire Hilt via KSP2** (`ksp(libs.hilt.compiler)`), not KAPT.
- **Standard wiring:** Annotate the `Application` class with `@HiltAndroidApp`, main
  `Activity` with `@AndroidEntryPoint`, `ViewModel`s with `@HiltViewModel` +
  `@Inject constructor(...)`, and `CoroutineWorker`s with `@HiltWorker` + `@AssistedInject`.
- **Prefer `@Binds` over `@Provides` for interface bindings:** Put `@Binds` inside an
  `abstract class` or `interface` `@Module` (`@InstallIn(SingletonComponent::class)`) so
  Dagger/Hilt generates zero unnecessary factory wrapper code. Reserve `@Provides` for
  third-party builders (`Room.databaseBuilder`, `OkHttpClient`, `Json`, `DataStore`).
- **Explicit coroutine dispatchers and scopes:** Provide qualified `@IoDispatcher`,
  `@DefaultDispatcher`, and `@ApplicationScope` bindings through a `:core:common`
  module so every repository and worker stays 100% testable with `TestDispatcher`.
- **Scope discipline:** Use `@Singleton` only for genuinely shared, thread-safe objects
  (database, `HttpClient`, repositories, `DataStore`). Never bind `Activity` or `View`
  references into `SingletonComponent`.

## First-Class Alternative: Metro DI

**Metro** (Kotlin FIR/IR compiler-plugin DI combining Dagger, Anvil, and `kotlin-inject`
ideas) is an emerging compile-time DI option delivering fast K2 builds without KSP/KAPT
stub overhead and built-in interop/migration paths from Dagger/Anvil/kotlin-inject:

- Preserve Metro in repositories that adopt it (`@DependencyGraph`, `@Inject`,
  `@ContributesBinding`, `@ContributesTo`).
- Keep domain classes constructor-injected and graph-agnostic so switching or testing
  implementations stays clean.

## Brownfield Parity: Koin And Dagger/Anvil

- **Koin:** Preserve Koin in repositories already using it; verify the Koin module graph
  in JVM unit tests via `module.verify()` so missing bindings fail in CI instead of at
  runtime.
- **Dagger 2 / Anvil:** Preserve existing Anvil/Dagger graphs in legacy enterprise apps
  and keep component boundaries aligned with Gradle feature modules.
