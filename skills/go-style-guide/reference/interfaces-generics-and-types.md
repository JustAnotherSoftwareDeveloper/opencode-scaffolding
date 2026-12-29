# Interfaces, Generics, And Types

Keep Go abstractions small, concrete-first, and easy to verify at compile time.

## Consumer-Side Small Interfaces

- **Accept interfaces, return concrete structs:** Define a narrow 1–3 method interface in
  the *consumer* package that uses it, rather than exporting a 15-method interface next
  to its sole implementation. Returning concrete structs lets callers access additional
  methods without breaking compatibility when the implementation grows.
- Introduce an interface when at least one of these holds: multiple implementations
  exist, callers need a narrow seam for testing/faking an external boundary (database,
  HTTP client, clock), or decoupling breaks a package dependency cycle.
- Name single-method interfaces with the `-er` suffix (`Reader`, `Validator`, `Signer`).

## Compile-Time Interface Checks

Verify interface satisfaction explicitly on implementations with blank-identifier
assertions so signature drift fails immediately at compile time instead of at a distant
call site:

```go
// Pointer implementation:
var _ OrderStore = (*PostgresOrderStore)(nil)

// Value implementation:
var _ fmt.Stringer = OrderStatus(0)
```

## Interface Pointer And Typed-Nil Traps

- Never accept a pointer to an interface (`*io.Reader`, `*OrderStore`); an interface
  value already wraps a concrete pointer or value.
- Return untyped `nil` from functions returning `error` (or any interface). Returning a
  typed nil pointer assigns a non-nil concrete type descriptor to the interface, making
  `err != nil` evaluate to `true`:

```go
// Bad: returns non-nil error interface wrapping (*ValidationError)(nil).
func validate(id string) error {
	var verr *ValidationError
	if id == "" {
		verr = &ValidationError{Field: "id"}
	}
	return verr
}

// Good: return explicit nil on the happy path.
func validate(id string) error {
	if id == "" {
		return &ValidationError{Field: "id"}
	}
	return nil
}
```

## Embedding Discipline

- Embed a type inside a struct only when promoting its entire method set is an
  intentional part of the outer type's API. Prefer a named field when you only want
  implementation reuse.
- Never embed `sync.Mutex`, `sync.RWMutex`, or internal helpers into an exported struct
  — embedding promotes `Lock`/`Unlock` onto the public surface.
- When overriding a method on an embedded type, remember that methods defined on the
  embedded type still dispatch to the embedded receiver, not the outer struct.

## Functional Options For Extensible Constructors

Use functional options when a constructor has 3+ optional settings or must stay
backward-compatible as new options are added. Keep the option interface unexported (or
use a typed `Option` function) so callers cannot forge invalid internal states:

```go
type ClientOption func(*clientConfig)

func WithTimeout(d time.Duration) ClientOption {
	return func(c *clientConfig) { c.timeout = d }
}

func WithLogger(l *slog.Logger) ClientOption {
	return func(c *clientConfig) {
		if l != nil {
			c.logger = l
		}
	}
}
```

For simple internal structs with 1–2 required dependencies, pass explicit positional
parameters or a plain `Config` struct instead of adding option boilerplate.

## Generics Craft Across Go 1.24–1.27

- Reach for generics when writing type-safe data structures, collection helpers, or
  adapters that would otherwise duplicate code or erase types through `any`. Keep plain
  interfaces when behavior polymorphism is all you need.
- **Go 1.24+ generic type aliases:** Use parameterized aliases (`type Set[T comparable] = map[T]struct{}`)
  when migrating a generic type across packages or providing a transparent shorthand
  without introducing a distinct named type.
- **Go 1.27+ generic methods:** Prefer a generic method on a concrete receiver when the
  receiver owns state (such as a cache, decoder, or transaction handle) and only the
  operation varies by type parameter. In brownfield repositories targeting Go 1.24–1.26,
  keep type-parameterized operations as package-level generic functions.

```go
// Go 1.27+: generic method avoids lifting T onto the Cache struct.
func (c *Cache) GetOrLoad[T any](ctx context.Context, key string, load func(context.Context) (T, error)) (T, error) {
	// ...
}
```

- **Defined types versus aliases:** Use a defined type (`type TenantID string`) to
  prevent accidental argument swaps between domain identifiers; use a type alias
  (`type OldConfig = NewConfig`) strictly for gradual, backward-compatible refactors.
