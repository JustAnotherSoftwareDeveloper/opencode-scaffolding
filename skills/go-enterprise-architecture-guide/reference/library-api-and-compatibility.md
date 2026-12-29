# Library API And Compatibility

Design reusable Go libraries and SDKs around minimal exported surfaces, `internal/`
encapsulation, zero-value usability, functional options, strict `v1.x` compatibility,
and lean dependency trees.

For Semantic Import Versioning (`/v2+` module paths), `retract` directives, `gorelease`
pre-tag checks, and VCS build metadata, load `go-tooling-guide` and consult
`go-tooling-guide -> reference/module-versioning-and-releases.md`.

## Exported API Minimalism And `internal/` Isolation

Every exported type, function, method, and struct field becomes a permanent contract
once a library reaches `v1.0.0`.

- **Keep the root package focused:** Export only the types and functions consumers
  directly call. Place transport helpers, wire codecs, retry mechanics, and internal
  data structures under `internal/` so implementation refactors never break callers.
- **Accept interfaces, return concrete structs:** Accept narrow standard-library
  interfaces (`io.Reader`, `fs.FS`, `http.RoundTripper`) or small 1–3 method interfaces
  as parameters, and return concrete structs (`*Client`, `*Result`) so adding methods to
  returned types later remains backward-compatible.
- **Avoid premature exported interfaces:** Exporting an interface prevents you from
  adding a method to it in a minor release without breaking every external
  implementation. Export an interface only when callers genuinely implement custom
  backends or plugins.

## Zero-Value Usability And Constructor Contracts

- **Make the zero value useful when invariants allow:** Structs like `Config`,
  `Buffer`, or `Limiter` should behave safely at their zero value (treating zero fields
  as sensible defaults) so callers can embed or allocate them without mandatory setup.
- **Enforce `New*` for types with required resources:** When a type requires a base
  URL, credentials, or an initialized pool, return `(*Client, error)` from
  `NewClient(baseURL string, opts ...Option)`, validate required inputs eagerly, and
  document that the zero value is invalid.

## Functional Options For Extensible Constructors

Keep required parameters positional and model optional behavior with functional options
so new settings can ship in minor releases without breaking callers or multiplying
constructor variants:

```go
type Option func(*clientConfig)

func WithHTTPClient(c *http.Client) Option {
	return func(cfg *clientConfig) {
		if c != nil {
			cfg.httpClient = c
		}
	}
}

func WithLogger(l *slog.Logger) Option {
	return func(cfg *clientConfig) {
		if l != nil {
			cfg.logger = l
		}
	}
}

func NewClient(baseURL string, opts ...Option) (*Client, error) {
	cfg := clientConfig{
		httpClient: defaultHTTPClient(),
		logger:     slog.New(slog.DiscardHandler), // Go 1.24+: silent unless caller opts in
	}
	for _, opt := range opts {
		if opt != nil {
			opt(&cfg)
		}
	}
	return buildClient(baseURL, cfg)
}
```

- When an option can fail validation, return `error` from `Option` (or validate the
  assembled `clientConfig` once in `NewClient`) and return a wrapped error rather than
  panicking.

## Backward-Compatible `v1.x` Evolution Rules

Protect downstream consumers from compilation or behavioral breaks across `v1.x`
releases:

- **Changes that break compatibility (require `/v2`):** Removing or renaming exported
  symbols, changing function parameter or return types, adding a method to an exported
  interface, removing or renaming exported struct fields, reordering fields when
  unkeyed struct literals are possible, or adding a non-comparable field (`slice`,
  `map`, `func`) to a previously comparable exported struct.
- **Safe additive patterns:**
  - Include at least one unexported field (or `_ struct{}`) on exported config structs
    to prevent callers from writing fragile unkeyed struct literals (`Config{"a", 1}`).
  - Add new behavior via new `With*` options, new exported methods on concrete structs,
    or new functions rather than mutating existing signatures.
  - Mark superseded APIs with `// Deprecated: Use NewFoo instead.` GoDoc comments while
    keeping them working throughout the major version.

## Dependency And Side-Effect Hygiene

Reusable libraries live inside someone else's binary—respect the host application:

- **Minimize transitive dependencies:** Solve tasks with the Go standard library first;
  never drag an entire web framework, ORM, or logging ecosystem into a small SDK.
- **Zero global side effects:** Never mutate `http.DefaultTransport`, `slog.Default()`,
  or `flag.CommandLine`; never register global `init()` hooks with network/disk I/O;
  never call `os.Exit`, `log.Fatal`, or write to `os.Stdout`/`os.Stderr` directly.
- **Silent by default:** Default a `nil` `*slog.Logger` to
  `slog.New(slog.DiscardHandler)` (Go 1.24+) so callers opt into library logs
  explicitly.
- **Keep dev tools out of `go.mod`:** Track linters and code generators in a separate
  `tools.mod` (`go tool -modfile=tools.mod ...`) rather than adding `tool` directives
  to a published library's root `go.mod` when minimizing downstream module-graph bloat
  matters.
