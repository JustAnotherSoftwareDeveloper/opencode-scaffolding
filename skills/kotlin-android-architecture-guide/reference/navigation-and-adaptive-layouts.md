# Navigation And Adaptive Layouts

Default greenfield Compose navigation to **Jetpack Navigation 3** with app-owned back
stacks and adaptive multi-pane scenes; preserve Navigation 2 or XML Fragment navigation
in brownfield apps unless migrating.

## Greenfield Default: Jetpack Navigation 3

Navigation 3 replaces opaque `NavController` string graphs with explicit, state-driven
back stacks owned by your application:

- **Typed `@Serializable` `NavKey` destinations:** Define routes as `@Serializable`
  implementations of `NavKey` (`data object HomeKey : NavKey`, `data class
  OrderDetailKey(val orderId: String) : NavKey`).
- **App-owned back stack (`SnapshotStateList<NavKey>`):** Hold navigation state with
  `rememberNavBackStack(...)` (survives configuration changes and process death) or a
  dedicated navigator/holder mutating the `SnapshotStateList<NavKey>`.
- **`NavDisplay` + `entryProvider`:** Render the active stack declaratively and bind
  each `NavKey` to its screen route composable (and scoped `ViewModel` via Navigation 3's
  `ViewModelStoreNavEntryDecorator` / saved-state decorators):

```kotlin
val backStack = rememberNavBackStack(HomeKey)

NavDisplay(
    backStack = backStack,
    onBack = { backStack.removeLastOrNull() },
    entryDecorators = listOf(
        rememberSaveableStateHolderNavEntryDecorator(),
        rememberViewModelStoreNavEntryDecorator(),
    ),
    entryProvider = entryProvider {
        entry<HomeKey> {
            OrdersRoute(onOpenOrder = { id -> backStack.add(OrderDetailKey(id.value)) })
        }
        entry<OrderDetailKey> { key ->
            OrderDetailRoute(orderId = OrderId(key.orderId))
        }
    },
)
```

- **Per-entry `ViewModel` scoping gotcha:** Always attach
  `rememberViewModelStoreNavEntryDecorator()` (alongside
  `rememberSaveableStateHolderNavEntryDecorator()`) in `entryDecorators`; omitting it
  silently scopes entry `ViewModel`s to the host `Activity` instead of clearing them when
  the `NavKey` pops off `backStack`.

- **Adaptive multi-pane layouts:** Pair `NavDisplay` with built-in scene strategies such
  as **`ListDetailSceneStrategy`** (using `WindowSizeClass` breakpoints) so tablet,
  foldable, and desktop-windowed form factors automatically display list and detail panes
  side-by-side from the exact same `NavKey` stack.

## Deep Links And Predictive Back

- Validate every incoming deep-link parameter at the entry boundary (reject malformed IDs
  and require auth checks before pushing protected keys onto the back stack).
- Support Android Predictive Back smoothly by mutating the back stack cleanly via
  `onBack` rather than overriding low-level `KeyEvent` handlers.

## Brownfield Parity: Navigation 2 And XML Views

- In existing **Navigation Compose 2.8+** apps, use type-safe `@Serializable` route
  objects (`composable<OrderDetailRoute>`) rather than raw string-interpolated routes.
- In brownfield **XML Views / Fragments** apps, preserve Safe Args and `ViewBinding`
  (clearing binding references in `onDestroyView()`), migrating incrementally screen-by-screen
  with `ComposeView` when modernization is requested.
