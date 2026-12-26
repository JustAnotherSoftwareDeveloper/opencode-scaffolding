# Android Unit, Robolectric, And ViewModel

Run the majority of Android verification on the local JVM (`./gradlew testDebugUnitTest`)
where feedback takes seconds and requires no emulator or KVM hardware.

## `ViewModel`, `MainDispatcherExtension` / `MainDispatcherRule`, And `StateFlow` Tests

Android `ViewModel`s use `Dispatchers.Main` via `viewModelScope` — override the main
dispatcher cleanly on the JVM using a JUnit 5 `MainDispatcherExtension` (or JUnit 4
`MainDispatcherRule` in JUnit 4 / Robolectric classes):

```kotlin
class MainDispatcherExtension(
    val dispatcher: TestDispatcher = StandardTestDispatcher(),
) : BeforeEachCallback, AfterEachCallback {
    override fun beforeEach(context: ExtensionContext) = Dispatchers.setMain(dispatcher)
    override fun afterEach(context: ExtensionContext) = Dispatchers.resetMain()
}
```

- Test `ViewModel`s purely on the JVM with handwritten fake repositories, fake `Clock`,
  `SavedStateHandle(mapOf(...))`, and Cash App `Turbine` (`viewModel.uiState.test { ... }`).
- Always test error states, empty states, loading-to-content transitions, and
  `SavedStateHandle` process-death initialization.

## Robolectric JVM Tests

Use **Robolectric** (`android { testOptions { unitTests.isIncludeAndroidResources = true } }`)
when unit tests need Android framework APIs (`Context`, `Intent`, resources, Compose
local UI tests, Room, WorkManager) without launching an emulator:

- Pin the target Robolectric SDK explicitly (`@Config(sdk = [35])`) or configure a
  project-wide `robolectric.properties` so tests stay deterministic.
- **JUnit 5 + Android JUnit 4 coexistence:** Robolectric's `@RunWith(RobolectricTestRunner::class)`,
  `createComposeRule()`, Room's `MigrationTestHelper`, and `@HiltAndroidTest` rely on
  JUnit 4 runners/rules. Include `junit-vintage-engine` on the JUnit Platform alongside
  JUnit 5 (`useJUnitPlatform()`) so pure JVM JUnit 5 unit tests and JUnit 4 Android
  rule-based tests execute seamlessly in one `./gradlew testDebugUnitTest` run.
- Prefer pure JVM unit tests (no Robolectric) whenever the class under test does not
  touch Android framework classes — Robolectric adds classloader startup overhead.

## Room, DataStore, WorkManager, And DI Test Doubles

- **Room:** Test DAO queries and `Flow` emissions using `Room.inMemoryDatabaseBuilder`
  (on Robolectric or instrumented runner) with `allowMainThreadQueries()` only in tests.
  Verify every schema upgrade hop with `MigrationTestHelper` against exported JSON
  schemas.
- **DataStore:** Construct a test `DataStore` backed by a JUnit `@TempDir` file and
  pass the test's `backgroundScope` so files never collide across parallel tests.
- **WorkManager:** Use `androidx.work:work-testing` (`TestListenableWorkerBuilder` for
  unit-testing one `CoroutineWorker` directly; `WorkManagerTestInitHelper` with
  `SynchronousExecutor` for testing constraints, unique work, and chaining).
- **Hilt & Metro test doubles:** For Hilt instrumented/Robolectric tests, annotate with
  `@HiltAndroidTest`, use `HiltTestApplication`, and swap fakes via `@TestInstallIn`
  (global fake module) or `@BindValue` (per-test override). For Metro or Koin, instantiate
  test graphs overriding fake bindings cleanly.
