# Test Architecture And Layers

Keep the bulk of verification in fast, deterministic JVM unit tests and reserve heavier
container, Robolectric, screenshot, and device suites for real integration boundaries.

## Greenfield Default vs. Kotest 6 Parity

- **Greenfield default:** **JUnit 5 (JUnit Platform) + `AssertK` + `kotlinx-coroutines-test`
  + Cash App `Turbine`**. Works identically across Enterprise JVM modules, pure Kotlin
  `:core:domain` modules, and Android JVM unit tests (`testDebugUnitTest`; add
  `junit-vintage-engine` in Android modules that also run JUnit 4 Robolectric, Compose,
  Room, or Hilt rules).
- **First-class Kotest 6 parity:** Preserve **Kotest 6** (`FunSpec`, `BehaviorSpec`,
  `StringSpec`, `shouldBe`, `checkAll`) in repositories already standardized on it. Run
  Kotest through the JUnit Platform (`useJUnitPlatform()`) and keep coroutine test mode
  (`coroutineTestScope = true`) aligned with `kotlinx-coroutines-test` rather than mixing
  competing schedulers.

## Test Pyramid And Gradle Suite Separation

- **Unit layer (fast, zero I/O, runs on every change):** Domain logic, value classes,
  serializers, mappers, Ktor pure services, Android `ViewModel`s, and repositories using
  handwritten in-memory fakes.
- **Integration / contract layer:** Real Postgres/Kafka via Testcontainers 2.0, Ktor
  `testApplication`, Spring Boot test slices, WireMock 3, or Android Robolectric / Room /
  WorkManager / screenshot tests.
- **End-to-end / device layer:** Android Gradle Managed Devices (GMD) instrumented UI
  flows, Macrobenchmarks, or containerized smoke tests.
- Separate slow JVM integration suites cleanly using Gradle's `jvm-test-suite` plugin
  (e.g., `./gradlew test` vs. `./gradlew integrationTest`) or JUnit `@Tag("integration")`
  in Maven (`./mvnw test` vs. `./mvnw verify`).

## Verified Fakes Over `MockK` Sprawl

- **Prefer handwritten fakes for owned abstractions:** A 25-line `FakeOrderRepository`
  backed by a `MutableStateFlow` tests real state transitions, works in both unit and
  Compose UI tests, and survives internal refactoring.
- **Verify fakes against shared contract tests** when a fake mirrors complex query or
  constraint behavior from Exposed/Room.
- **Scope `MockK` narrowly:** Use `MockK` (`coEvery`, `coVerify`) only at thin third-party
  boundaries where building a fake is disproportionate. Reject `mockk(relaxed = true)`
  and excessive internal call-order verification (`verifySequence`) that couples tests
  to implementation details.
