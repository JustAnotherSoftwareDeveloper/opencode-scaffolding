# Android Compose UI And Semantics

Test Jetpack Compose screens through the accessibility semantics tree — never by
reaching into internal state objects or brittle pixel coordinates.

## Compose Test Rules (JVM Robolectric vs. Instrumented)

- **Stateless screen tests (`createComposeRule()`):** Pass `OrdersUiState` and callback
  lambdas directly into `OrdersScreen(...)`. These run fast on the local JVM with
  Robolectric (`testDebugUnitTest`, using JUnit 4 `@get:Rule` with `junit-vintage-engine`
  when paired with JUnit 5) as well as on devices (`androidTest`).
- **Full Activity / Hilt / Navigation tests (`createAndroidComposeRule<MainActivity>()`
  or `HiltTestActivity`):** Use when testing real `Activity` integration, Hilt graph
  injection, system back handling, or full Navigation 3 flows.

## Semantics-First Queries And Accessibility

- **Prefer user-facing semantics over `testTag`:** Query nodes with `onNodeWithText(...)`,
  `onNodeWithContentDescription(...)`, or `hasClickAction()` / `hasStateDescription(...)`
  so UI tests simultaneously validate screen-reader accessibility.
- Reserve `Modifier.testTag("...")` strictly for non-text visual containers or dynamic
  lists where no unique user-visible label exists.
- **Enable accessibility checks** (Compose UI accessibility checks / ATF) in UI test
  suites to catch missing content descriptions, insufficient touch targets (< 48dp), and
  contrast regressions automatically.
- **Synchronization:** Let Compose's `composeTestRule.waitForIdle()` and `mainClock`
  (`autoAdvance = false` + `advanceTimeBy(...)` for animations) drive timing deterministically
  instead of `Thread.sleep`. Use `waitUntil(timeoutMillis) { ... }` only when awaiting
  genuine asynchronous external signals.

## Navigation 3 UI Verification

- Because Navigation 3 exposes the back stack as an app-owned `SnapshotStateList<NavKey>`,
  assert both visible destination semantics AND exact `backStack` contents cleanly:
  verify pushing a detail `NavKey`, triggering `onBack` / system back, and adaptive
  `ListDetailSceneStrategy` rendering across compact vs. expanded window sizes using
  `DeviceConfigurationOverride.ForcedSize(...)`.
