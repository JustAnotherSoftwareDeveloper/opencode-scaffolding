# Android Instrumented, GMD, And Macrobenchmark

Reserve real-emulator and physical-device suites for behavior the JVM cannot verify:
process death, real SQLite/Room migrations, Keystore crypto, deep links, R8-minified
end-to-end flows, and cold-startup/frame-timing performance.

## AndroidJUnitRunner And Instrumented Hygiene

- Keep `src/androidTest` lean and deterministic: disable system animations in CI, use
  `HiltTestRunner` (subclassing `AndroidJUnitRunner` with `HiltTestApplication`) when
  using Hilt, and substitute fake network backends or WireMock/MockWebServer so
  instrumented tests never depend on live internet endpoints.
- **Honest environment reporting:** In headless agent/CI environments lacking an Android
  SDK, emulator image, or Linux KVM acceleration, never fake instrumented pass results —
  report JVM/lint/unit results clearly and mark instrumented verification as `PARTIAL`
  (or `BLOCKED` if device execution was explicitly required).

## Gradle Managed Devices (GMD)

Configure **Gradle Managed Devices** inside `android { testOptions { managedDevices { ... } } }`
so CI and local developers run instrumented tests on identical, automatically managed
emulator images (typically ATD — Automated Test Device — images for faster headless runs):

```kotlin
android {
    testOptions {
        managedDevices {
            localDevices {
                create("pixel6Api35") {
                    device = "Pixel 6"
                    apiLevel = 35
                    systemImageSource = "aosp-atd"
                }
            }
        }
    }
}
```

- Execute with `./gradlew pixel6Api35DebugAndroidTest` (or a device group task) and
  enable test sharding on large suites to keep CI wall-clock time bounded.

## Macrobenchmark And Baseline Profile Verification

- Place performance benchmarks in a dedicated `:benchmarks` module (`com.android.test`
  paired with `androidx.baselineprofile`) targeting the non-debuggable, R8-minified
  `benchmark` build type (never `debug`).
- Measure concrete user journeys with `StartupTimingMetric` (`StartupMode.COLD`, TTID /
  TTFD) and `FrameTimingMetric` (janky frame percentiles during `LazyColumn` scroll)
  across `CompilationMode.None()` vs. `CompilationMode.Partial()` (Baseline Profile
  applied) so regressions show up quantitatively before release.
- Run Macrobenchmarks on physical devices or consistent CI benchmark rigs (virtualized
  emulators are suitable for Baseline Profile generation and smoke checks, not absolute
  millisecond latency sign-off).
