# Packages, Visibility, And Layout

Design Go packages around cohesive domain capabilities with minimal exported surface
area and explicit dependency construction.

## Package Naming And Stutter Avoidance

- Name packages with short, singular, lowercase nouns (`order`, `billing`, `auth`,
  `token`) that describe what the package provides rather than what it contains.
- Avoid dumping-ground names (`util`, `utils`, `common`, `helpers`, `shared`, `models`,
  `types`) — they attract unrelated dependencies and trigger import cycles.
- Omit the package name from exported identifiers so call sites stay concise:

```go
// Good: package-qualified call sites read naturally.
package order

type Service struct{ /* ... */ }
func NewService(store Store) *Service { /* ... */ }

// Bad: stutters as order.OrderService and order.NewOrderService.
type OrderService struct{ /* ... */ }
func NewOrderService(store OrderStore) *OrderService { /* ... */ }
```

## Visibility And `internal/` Boundaries

- Keep application-only packages under `internal/` so the Go compiler enforces module
  encapsulation; expose packages outside `internal/` only when external modules are
  intended to import and depend on their stability.
- Start declarations unexported (`camelCase`) and export (`PascalCase`) only types,
  functions, and fields required by callers outside the package.
- Keep package APIs narrow: prefer exposing a cohesive service or client type over
  exposing ten raw helper functions that reveal internal storage layout.

## Eliminate `init()` And Mutable Package Globals

- Construct dependencies explicitly in `main` (or a composition helper) and pass them
  through `New*` constructors. Hidden package-level state breaks parallel tests, hides
  initialization order bugs, and couples unrelated call paths.
- Reject `init()` functions that read environment variables, open files, register CLI
  flags, dial networks, or mutate shared state.
- Reserve `init()` strictly for narrow, deterministic registration hooks required by
  external contracts (for example, `database/sql` drivers or image codecs imported via
  blank import `_ "image/png"`), and keep immutable precompiled regexps in unexported
  package variables (`var slugRE = regexp.MustCompile(...)`).

```go
// Good: explicit construction with injectable clock and store.
type Service struct {
	store Store
	now   func() time.Time
}

func NewService(store Store, now func() time.Time) *Service {
	if now == nil {
		now = time.Now
	}
	return &Service{store: store, now: now}
}
```

## File Organization And Imports

- Split a package across files by cohesive responsibility (`client.go`, `retry.go`,
  `options.go`) rather than creating one file per struct or dumping everything into one
  giant file.
- Place package-level GoDoc in `doc.go` once a package spans multiple files.
- Keep imports standard: avoid dot imports (`. "pkg"`) even in tests, avoid blank
  imports outside `main` or test files except where explicitly registering a driver, and
  alias imports only to resolve genuine name collisions.

## Receiver Naming And Consistency

- Name method receivers with a consistent 1–2 letter abbreviation derived from the type
  (`s` for `Service`, `c` for `Client`, `r` for `Reconciler`). Never use `this`, `self`,
  or `me`.
- Keep every method on a given type consistently on either pointer receivers (`*T`) or
  value receivers (`T`):
  - Use pointer receivers when any method mutates state, when the struct contains a
    non-copyable field (`sync.Mutex`, `sync.WaitGroup`, `atomic.*`), or when the struct
    is large.
  - Use value receivers for small, immutable value types (`netip.Addr`, `time.Time`,
    IDs, money values).
