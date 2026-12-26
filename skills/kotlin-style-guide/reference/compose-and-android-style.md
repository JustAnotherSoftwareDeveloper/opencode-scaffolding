# Compose And Android Style

Branch-specific code-level Kotlin style rules for Jetpack Compose and Android modules,
aligned with the Android Kotlin Style Guide and Jetpack Compose API Guidelines. For
app-level Compose UDF, Navigation 3, DI, and Baseline Profiles, load
`kotlin-android-architecture-guide`.

## Android Formatting Delta

- Respect Android's **100-character line limit** and **4-space indentation** (matching
  `ktlint` `android_studio` style or `ktfmt --kotlinlang-style`; keep 2-space
  `ktfmt --google-style` only in brownfield repos already configured for it).
- Avoid `R.*` wildcard imports, deprecated `kotlinx.android.synthetic.*` imports, and
  legacy `ViewBinding` internals inside Compose UI files.

## `@Composable` Naming And Signatures

- **Naming:**
  - UI-emitting `@Composable` functions returning `Unit` use **`PascalCase`**
    (`OrderSummaryCard`, `CheckoutScreen`).
  - Value-returning `@Composable` functions (factories, remember helpers) use
    **`camelCase`** (`rememberCheckoutState`, `defaultCardColors`).
- **`Modifier` parameter contract:**
  - Every public UI-emitting `@Composable` accepts `modifier: Modifier = Modifier` as its
    **first optional parameter** (after required parameters, before other optional
    parameters and trailing content lambdas).
  - Apply the incoming `modifier` exactly once to the root layout inside the composable;
    never pass the caller's `modifier` down to multiple child layouts.
- **Slot APIs over parameter explosion:** Accept trailing `@Composable () -> Unit` slot
  lambdas (`title: @Composable () -> Unit`, `actions: @Composable RowScope.() -> Unit`)
  when components need flexible nested UI instead of adding 10+ boolean/string flags.

```kotlin
@Composable
fun OrderSummaryCard(
    order: OrderUiModel,
    onSelect: (OrderId) -> Unit,
    modifier: Modifier = Modifier,
) {
    Card(
        onClick = { onSelect(order.id) },
        modifier = modifier,
    ) {
        // ...
    }
}
```

## State Hoisting, Stability, And Side Effects

- **Split stateful route vs. stateless screen:** Keep `ViewModel` / `hiltViewModel()` and
  `collectAsStateWithLifecycle()` at the screen route (`CheckoutRoute`), passing plain
  immutable `uiState` and event lambdas into a stateless `CheckoutScreen` so `@Preview`
  and UI tests run without DI or `ViewModel` wiring.
- **Stable parameters:** Pass immutable data classes, primitives, and `ImmutableList` (or
  configure `compose_compiler_config.conf`) so Strong Skipping Mode can skip recomposition
  cleanly. Never pass mutable `ArrayList` or unstable `ViewModel` references into leaf
  composables.
- **Remember expensive derivations:** Wrap derived UI values that change less often than
  their inputs in `remember { derivedStateOf { ... } }` (for example, scroll threshold
  booleans) and key `remember(order.id)` explicitly whenever cached state depends on
  inputs.
- **Side effects only in effect APIs:** Keep composition bodies pure and idempotent. Use
  `LaunchedEffect(key)` for coroutine work tied to composition, `DisposableEffect(key)`
  for listener registration with `onDispose`, and `rememberCoroutineScope()` for user
  interaction callbacks.

## Android Context And Lifecycle Hygiene

- Never store an `Activity` or `View` `Context` inside a `ViewModel`, `Repository`, or
  `object` singleton — use `@ApplicationContext` strictly where system services require
  it, and resolve formatted strings/resources in the UI layer (or via `UiText` resource
  IDs) rather than calling `context.getString(...)` inside a `ViewModel`.
- Avoid `lateinit` references to Android `View`s or `Fragment` bindings surviving past
  `onDestroyView()` in brownfield XML modules.
