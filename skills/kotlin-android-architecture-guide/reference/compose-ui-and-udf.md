# Compose UI And UDF

Drive every Jetpack Compose screen with **Unidirectional Data Flow (UDF)**: state flows
down as an immutable snapshot, and user events flow up as callbacks.

## `ViewModel` + Immutable `StateFlow` Pattern

- Expose one cohesive `StateFlow<ScreenUiState>` per screen (`sealed interface` or
  immutable `data class`) created via `combine(...).stateIn(viewModelScope,
  SharingStarted.WhileSubscribed(5_000), ScreenUiState.Loading)`.
- Always collect UI state in Compose with **`collectAsStateWithLifecycle()`** (from
  `androidx.lifecycle:lifecycle-runtime-compose`), never bare `collectAsState()`, so
  upstream flows pause cleanly when the UI enters `STOPPED`.
- **Separate stateful route from stateless screen:**
  - `OrdersRoute(onOpenOrder: (OrderId) -> Unit, modifier: Modifier = Modifier, viewModel: OrdersViewModel = hiltViewModel())`
    collects state and forwards callbacks.
  - `OrdersScreen(uiState: OrdersUiState, onOpenOrder: (OrderId) -> Unit, onRefresh: () -> Unit, modifier: Modifier = Modifier)`
    is pure UI with zero `ViewModel`/DI references, enabling fast `@Preview`s and
    screenshot tests.

```kotlin
@Composable
fun OrdersRoute(
    onOpenOrder: (OrderId) -> Unit,
    modifier: Modifier = Modifier,
    viewModel: OrdersViewModel = hiltViewModel(),
) {
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()
    OrdersScreen(
        uiState = uiState,
        onOpenOrder = onOpenOrder,
        onRefresh = viewModel::refresh,
        modifier = modifier,
    )
}
```

## One-Off Events As State

- Model transient user messages (snackbars, banners, error dialogs) and navigation
  triggers as explicit fields inside `UiState` with an `onEventConsumed(eventId)`
  callback back to the `ViewModel` — avoid fire-and-forget `Channel`/`SharedFlow` events
  that can be dropped during configuration changes or background transitions:

```kotlin
// Bad: fire-and-forget Channel event can drop across background/config changes
val events = Channel<UiEvent>(Channel.BUFFERED)

// Good: state-backed transient message cleared explicitly by the UI
data class OrdersUiState(
    val items: List<OrderUiModel> = emptyList(),
    val userMessage: UserMessage? = null,
)
// UI shows snackbar when userMessage != null, then calls viewModel.onMessageShown(id)
```

## Strong Skipping, Stability, And Effects

- **Strong Skipping Mode** (default since Kotlin 2.0.20) skips composables whose
  unstable parameters match by instance equality and auto-remembers lambdas, but immutable
  UI models (`val` properties, `ImmutableList` or `compose_compiler_config.conf` for
  external types) still minimize unnecessary recompositions.
- Keep `ViewModel`s free of Android `View`/`Activity`/`Context` references; expose
  `UiText` resource IDs or domain values and format strings in Compose.
- Use `LaunchedEffect(key)` for composition-bound suspending work, `DisposableEffect`
  with `onDispose` for observers/listeners, and `rememberUpdatedState` when an effect
  needs the latest callback without restarting.
