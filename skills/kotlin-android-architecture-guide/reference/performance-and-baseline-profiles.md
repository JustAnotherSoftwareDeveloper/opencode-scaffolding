# Performance And Baseline Profiles

Smooth 60/120 Hz rendering and fast cold startup require keeping the main thread clear,
minimizing Compose recomposition work, and shipping verified Baseline Profiles.

## Cold Startup Optimization

- **Keep `Application.onCreate()` minimal:** Never perform synchronous disk I/O, Room
  queries, heavy reflection, or eager SDK initialization on the main thread during startup.
  Defer non-critical SDKs lazily or via `androidx.startup` / background coroutines.
- **Profile on release (R8-minified) builds, never `debug`:** Debuggable builds disable
  ART optimizations and R8 inlining, distorting startup and frame timing by 2x–5x. Use a
  non-debuggable `benchmark` build type (see
  `kotlin-tooling-guide -> reference/android-agp-ksp-and-compose-compiler.md`).

## Compose Recomposition And Scroll Smoothness

- **Always provide stable `key` and `contentType` in `LazyColumn` / `LazyRow` /
  `LazyVerticalGrid`:** Stable IDs (`key = { it.id.value }`) prevent item state loss and
  unnecessary recomposition on list updates, while `contentType` lets Compose recycle
  compositions efficiently across heterogeneous rows.
- **Defer state reads to layout/draw phases:** Pass lambda-backed modifiers
  (`Modifier.offset { IntOffset(0, scrollOffset()) }`, `Modifier.graphicsLayer { alpha = ... }`)
  instead of reading rapidly changing scroll/animation state directly in composition.
- **Use `remember { derivedStateOf { ... } }`** when deriving coarse UI booleans (such as
  "show scroll-to-top button") from high-frequency state (`LazyListState.firstVisibleItemIndex`).
- Inspect Compose Compiler metrics (`composeCompiler` reports) only when hunting
  verified jank rather than guessing at stability.

## Baseline Profiles And Macrobenchmark

- **Ship Baseline Profiles (`baseline-prof.txt`)** covering cold startup, primary
  Navigation 3 transitions, and main scrolling feeds so ART ahead-of-time compiles hot
  code paths on install/update instead of janking on first launch.
- Wire `androidx.baselineprofile` in Gradle (see
  `kotlin-tooling-guide -> reference/android-lint-r8-and-shrinking.md`) and verify real
  TTID/TTFD and `FrameTimingMetric` improvements with Macrobenchmark.

## Memory And Leak Hygiene

- Avoid capturing `Activity`, `Fragment`, or `View` references inside long-lived
  callbacks, repositories, or `object` singletons (for `ViewModel` and `DisposableEffect`
  lifecycle rules, see [Compose UI And UDF](compose-ui-and-udf.md)).
- Configure `Coil` or `Glide` with bounded target sizes and disk/memory cache limits
  rather than decoding full-resolution bitmaps into heap memory.
