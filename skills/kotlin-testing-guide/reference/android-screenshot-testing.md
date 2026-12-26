# Android Screenshot Testing

Screenshot tests catch visual regressions (clipping, RTL mirroring, font scaling, dark
mode, adaptive pane breakage) on the JVM in seconds without spinning up emulators.

## Official Track: Compose Preview Screenshot Testing

Match the repository's AGP 9.x minor track carefully:

- **AGP 9.0–9.4 (`com.android.compose.screenshot` plugin):**
  - Apply `id("com.android.compose.screenshot")` (`0.0.1-alpha12+` required for AGP 9.0+)
    and enable `experimentalProperties["android.experimental.enableScreenshotTest"] = true`
    in the module's `android { ... }` block where required by the plugin track.
  - Place screenshot tests in the dedicated **`screenshotTest` source set**
    (`src/screenshotTest/kotlin/...`) annotating stateless preview functions with both
    `@Preview` and **`@PreviewTest`** (`com.android.compose.screenshot.PreviewTest`).
  - Record/update reference images with `./gradlew updateDebugScreenshotTest` (or
    `updateScreenshotTest`) and validate in CI with `./gradlew validateDebugScreenshotTest`
    (or `validateScreenshotTest`), inspecting generated side-by-side HTML diff reports on
    failure.
- **AGP 9.5+ native test suites transition:** Starting in **AGP 9.5+** (introduced in
  `AGP 9.5.0-alpha03+`), Google transitions Compose Preview Screenshot Testing natively
  into AGP's **test suites framework**, deprecating the standalone
  `com.android.compose.screenshot` plugin. Check the repo's AGP version before adding
  the legacy standalone plugin on AGP 9.5+.

## First-Class Alternatives: Roborazzi And Paparazzi

Preserve existing screenshot frameworks in brownfield repos or choose them when mature
stable tooling is required:

- **Roborazzi (`io.github.takahirom.roborazzi`):** Runs on top of Robolectric +
  Compose UI test rules, supporting interactive state capture (scrolling, dialogs, click
  sequences), custom diff thresholds, and Git LFS / CI diff artifacts.
- **Paparazzi (`app.cash.paparazzi`):** Renders directly on Android Studio's `layoutlib`
  without Robolectric for ultra-fast stateless component snapshots (no interactive
  Android runtime simulation).

## Golden-Image CI Hygiene

- **Render goldens on one consistent OS/JDK environment (typically Linux CI or Docker):**
  Font hinting and subpixel anti-aliasing differ between macOS and Linux, causing spurious
  diffs when developers commit macOS-rendered PNGs against Linux CI.
- **Cover high-leverage visual matrices selectively:** Test light + dark theme, large
  font scale (`fontScale = 1.5f` or `2.0f`), RTL locale, and compact vs. expanded tablet
  widths on key design-system and screen states — avoid screenshotting every trivial
  intermediate state.
- Pass fixed dummy data and deterministic clocks/images into screenshot previews (no
  network image fetches or animated spinners).
