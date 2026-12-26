# Android Lint, R8, And Shrinking

Android delivery quality depends on catching platform API misuse at lint time and
verifying release shrinking with R8 Full Mode before shipping.

## Android Lint And Compose Lint Checks

- **Baseline and strictness (`android { lint { ... } }`):**
  - Enable `abortOnError = true`, `warningsAsErrors = true` (greenfield),
    `checkDependencies = true` on `:app` for CI release verification, and
    `sarifReport = true` / `xmlReport = true` for CI annotations.
  - In brownfield repos, check in `lint-baseline.xml` to prevent new violations while
    burning down legacy warnings incrementally rather than disabling lint checks globally.
- **Run `./gradlew lintDebug` in fast CI** (and `lintRelease` or vital-release checks
  before release packaging).
- **Compose-specific lint rules:** Keep AndroidX Compose lint detectors active (bundled
  with Compose artifacts) alongside `io.nlopez.compose.rules` in `ktlint`/`detekt` to
  catch missing `Modifier` defaults, unremembered state allocations, and side-effect
  misuse.

## R8 Full Mode And Resource Shrinking

**R8 Full Mode** is the default in AGP 8.0+ and AGP 9.0+ — do not disable it globally
via `android.enableR8.fullMode=false` unless diagnosing a third-party library bug during
a scoped brownfield migration.

- **Release configuration baseline:**

```kotlin
buildTypes {
    release {
        isMinifyEnabled = true
        isShrinkResources = true
        proguardFiles(
            getDefaultProguardFile("proguard-android-optimize.txt"),
            "proguard-rules.pro",
        )
    }
}
```

- **Prefer `proguard-android-optimize.txt`** (not the non-optimizing `proguard-android.txt`)
  so R8 can inline, devirtualize, and eliminate dead branches.
- **Minimal, surgical keep rules:**
  - Prefer compile-time serialization (`kotlinx.serialization`) and KSP2 codegen over
    reflection so apps need almost zero custom `-keep` rules.
  - Never add broad wildcard keeps (`-keep class com.example.** { *; }`) that defeat R8
    shrinking and expose internal symbols.
  - For Android libraries (AARs), ship consumer rules via
    `consumerProguardFiles("consumer-rules.pro")` scoping keeps strictly to reflected
    public entry points.
- **Always smoke-test the minified release build** (`assembleRelease` / `benchmark` build
  type) locally or on CI — R8 Full Mode aggressively strips unused default constructors,
  generic type signatures, and unreferenced fields that work fine in `debug`.

## Baseline Profile Gradle Plugin

- Apply `androidx.baselineprofile` to `:app` (and library modules shipping library
  profiles) paired with a dedicated `:benchmarks` test module
  (`com.android.test` + `androidx.baselineprofile`).
- Commit generated `baseline-prof.txt` artifacts under `src/release/generated/baselineProfiles/`
  (or configured output) and regenerate them when startup paths, Navigation 3 routes, or
  critical scrolling screens change.
- Verify profile compilation via Macrobenchmark cold-startup runs rather than assuming
  generated rules improved startup.
