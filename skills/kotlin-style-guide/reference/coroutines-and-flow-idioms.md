# Coroutines And Flow Idioms

Structured concurrency ensures every launched coroutine has a clear owner, bounded
lifetime, and deterministic cancellation path across both JVM servers and Android apps.

## Structured Concurrency And Scope Ownership

- **Never use `GlobalScope`:** Launch coroutines in an explicit, lifecycle-bound
  `CoroutineScope` (`coroutineScope { ... }`, `supervisorScope { ... }`, Android
  `viewModelScope`, or an injected application scope with explicit shutdown).
- **Never expose `suspend` functions that leak detached work:** A `suspend` function
  should complete all child work before returning via `coroutineScope { ... }`. Only
  classes owning a scope (`ViewModel`, background worker) should launch fire-and-forget
  background jobs.
- **Avoid `runBlocking` in production paths:** Never call `runBlocking` inside a
  `suspend` function, on the Android main thread, or inside Ktor/Netty event-loop
  threads (causes deadlocks and thread starvation). Restrict `runBlocking` to `main()`
  bootstrap entry points or Java interop bridges where callers are already on blocking
  threads.

## Main-Safety And Dispatcher Injection

- **Inject `CoroutineDispatcher`s instead of hardcoding `Dispatchers.IO` or
  `Dispatchers.Default`:** Accept dispatchers via constructor parameters (defaulting to
  `Dispatchers.IO` / `Dispatchers.Default` only when DI is absent) so tests can substitute
  `StandardTestDispatcher` deterministically.
- **Make `suspend` functions main-safe:** Repositories, DAOs, and file/network clients
  must switch onto their injected I/O or CPU dispatcher internally via
  `withContext(ioDispatcher) { ... }` so callers (especially Android `ViewModel`s on
  `Dispatchers.Main`) can call them safely without manual thread switching.
- **Cleanup under cancellation:** Wrap mandatory suspending cleanup (such as releasing a
  distributed lock or flushing a close frame) inside `withContext(NonCancellable) { ... }`
  within `finally`, keeping the block brief and non-blocking.

## Flow, `StateFlow`, And `SharedFlow`

- **Cold `Flow` for streams, hot `StateFlow` for UI/observable state:** Expose cold
  `Flow<T>` from repositories and data sources; convert to hot `StateFlow<UiState>` at
  the presentation boundary with `stateIn(scope, SharingStarted.WhileSubscribed(5_000), initial)`.
- **Avoid `SharingStarted.Eagerly` or `Lazily` for UI streams:** `WhileSubscribed(5_000)`
  keeps upstream subscriptions alive across Android configuration changes while cancelling
  them once the app backgrounds.
- **Choose the right switching operator:**
  - `flatMapLatest` / `collectLatest`: cancels in-flight work when a new input arrives
    (search-as-you-type, screen filter updates).
  - `flatMapConcat`: preserves strict sequential ordering (command queues, ordered sync).
  - `flatMapMerge`: bounded parallel fan-out (`concurrency = N`) when order does not matter.
- **Mutable state encapsulation:** Keep `private val _state = MutableStateFlow(...)`
  private and expose `val state: StateFlow<UiState> = _state.asStateFlow()`. Always update
  state atomically with `_state.update { it.copy(...) }` instead of `_state.value =
  _state.value.copy(...)` (which drops concurrent updates).
