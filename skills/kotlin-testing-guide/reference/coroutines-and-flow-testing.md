# Coroutines And Flow Testing

Deterministic virtual time and structured coroutine test scopes prevent the two classic
Kotlin test failures: flaky `Thread.sleep` waits and hanging tests from uncanceled hot
flows.

## `runTest` And `TestDispatcher` Choice

- Wrap every suspending unit test in `runTest { ... }` from `kotlinx-coroutines-test`.
  `runTest` automatically skips `delay(...)` calls via its `TestCoroutineScheduler`.
- **Default to `StandardTestDispatcher(testScheduler)`:** Queues newly launched coroutines
  instead of running them eagerly, letting you assert intermediate states (for example,
  `Loading` before `Content`) via `runCurrent()`, `advanceTimeBy(...)`, and
  `advanceUntilIdle()`.
- **Use `UnconfinedTestDispatcher(testScheduler)` selectively:** Useful only when
  testing eager state collection where intermediate loading states are not under test;
  do not make it a blanket default that hides race conditions.
- **Always inject the test dispatcher** into repositories, workers, and `ViewModel`s
  (never hardcode `Dispatchers.IO` or `Dispatchers.Default` in production code).

## Background Work And `backgroundScope`

- Launch infinite hot-flow collectors or periodic background loops inside
  `backgroundScope` (provided by `runTest`) instead of `this` (`TestScope`). `runTest`
  automatically cancels `backgroundScope` when the test body completes, preventing
  `UncompletedCoroutinesError` timeouts while still catching leaked child coroutines in
  the main scope.

## Deterministic `Flow` Assertions With Cash App `Turbine`

Use `app.cash.turbine:turbine` (`flow.test { ... }`) for any multi-emission `Flow`,
`StateFlow`, or `SharedFlow`:

```kotlin
@Test
fun debouncesSearchQueriesAndEmitsResults() = runTest {
    val repo = FakeSearchRepository()
    val viewModel = SearchViewModel(repo, StandardTestDispatcher(testScheduler))

    viewModel.results.test {
        assertThat(awaitItem()).isEqualTo(SearchUiState.Empty)
        viewModel.onQueryChanged("kot")
        viewModel.onQueryChanged("kotlin")
        advanceTimeBy(301.milliseconds)
        assertThat(awaitItem()).isEqualTo(SearchUiState.Loaded(repo.kotlinMatches))
        expectNoEvents()
    }
}
```

- Prefer `awaitItem()`, `expectNoEvents()`, and `awaitComplete()` / `awaitError()` over
  `flow.take(n).toList()` (which hangs silently if an emission never arrives).
- For `StateFlow` (which never completes), either finish assertions inside `.test { ... }`
  (Turbine cancels automatically at block exit) or call `cancelAndIgnoreRemainingEvents()`
  only when trailing emissions are intentionally outside the assertion scope.
- Use `turbineScope { ... }` when asserting coordinated emissions across two or more
  concurrent flows.
