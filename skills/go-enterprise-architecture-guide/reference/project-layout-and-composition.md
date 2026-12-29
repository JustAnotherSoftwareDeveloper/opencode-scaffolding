# Project Layout And Composition

Organize Enterprise Go repositories around domain capabilities, compiler-enforced
`internal/` boundaries, and explicit top-down wiring in `cmd/` with zero hidden
dependency-injection magic.

## Standard Repository Layout

Follow the official Go module layout so builds, imports, and visibility stay obvious:

```text
myservice/
├── cmd/
│   ├── server/main.go        # HTTP/ConnectRPC service entrypoint
│   ├── worker/main.go        # Outbox or queue consumer entrypoint
│   └── myctl/main.go         # Companion operator or admin CLI
├── internal/
│   ├── config/               # Typed config loading and validation
│   ├── order/                # Domain capability: service, errors, store interface, HTTP/RPC handlers
│   ├── billing/              # Independent domain capability
│   ├── storage/              # PostgreSQL pool, goose migrations, sqlc generated queries
│   └── platform/             # Focused infrastructure adapters (telemetry, auth, httpserver)
├── api/                      # Protobuf definitions, OpenAPI specs
├── gen/                      # Committed generated protobuf/ConnectRPC code
├── go.mod
└── go.sum
```

- **Group by domain capability, not horizontal layer:** Put order business logic,
  domain types, and its handler wiring in `internal/order/` rather than scattering one
  feature across `controllers/`, `services/`, `models/`, and `repositories/`.
- **Default everything non-public to `internal/`:** The Go compiler prevents external
  modules from importing `internal/` packages. Add a top-level `pkg/` directory (or
  exportable root packages) only when another repository intentionally imports those
  types as a versioned library contract.
- **Avoid dumping-ground packages:** Reject generic `util`, `common`, or `helpers`
  packages. Keep `internal/platform/` partitioned into small cohesive subpackages
  (`platform/telemetry`, `platform/auth`) with clear ownership.

## Multi-Binary Go Repositories

Go services frequently ship an API server, a background worker, and an admin or user
CLI from one module. Keep each `cmd/<binary>/` directory minimal (typically `main.go`
plus binary-specific command wiring) and share domain logic, storage adapters, and
configuration parsing through `internal/`.

- Never let `cmd/a` import `cmd/b`; extract shared wiring into `internal/app` or the
  relevant domain package.
- Keep heavy CLI-only dependencies (such as TUI renderers) isolated from `cmd/server`
  and server-only dependencies (such as HTTP routers or SQL drivers) isolated from
  thin client CLIs so each binary stays small and auditable.

## Composition Root And Explicit Wiring

Wire the entire dependency graph explicitly in `cmd/<app>/main.go` via a testable
`run` function. Avoid reflection-based DI containers (`fx`, `dig`) and codegen DI
(`wire`) on greenfield services—manual constructor wiring gives compile-time safety,
instant navigation, and trivial testability.

```go
func main() {
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	if err := run(ctx, os.Args[1:], os.Stdout, os.Stderr); err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(1)
	}
}

func run(ctx context.Context, args []string, stdout, stderr io.Writer) error {
	cfg, err := config.Load()
	if err != nil {
		return fmt.Errorf("load config: %w", err)
	}
	logger := telemetry.NewLogger(stderr, cfg.LogLevel)

	pool, err := storage.OpenPool(ctx, cfg.DatabaseURL)
	if err != nil {
		return fmt.Errorf("open database: %w", err)
	}
	defer pool.Close()

	orderStore := storage.NewOrderRepository(pool)
	orderSvc := order.NewService(orderStore, logger)
	router := httpserver.NewRouter(orderSvc, logger)

	return httpserver.Serve(ctx, cfg.HTTPAddr, router, logger)
}
```

- **Zero package-level singletons:** Pass `*slog.Logger`, `*pgxpool.Pool`, clocks, and
  clients explicitly via constructors so tests instantiate isolated service graphs in
  parallel without global state.
- **Brownfield DI parity:** Preserve `uber-go/fx` or `google/wire` in existing
  repositories unless migration is explicitly requested; keep business packages unaware
  of the DI framework by wiring constructors only in the composition module.

## Dependency Direction And Consumer Interfaces

Enforce an acyclic dependency graph pointing inward toward domain packages:

- **Define interfaces at the consumer:** `internal/order` declares the narrow `Store`
  interface (`order.Store`, avoiding stuttering `order.OrderStore`) containing only the
  methods `order.Service` actually calls. `internal/storage` returns concrete
  `*OrderRepository` structs that satisfy `order.Store` implicitly without importing
  `internal/order` (or importing only shared domain value types when necessary).
- **Keep domain packages free of transport imports:** Avoid importing `net/http`,
  `chi`, or `connectrpc` inside core domain services so the same service powers HTTP,
  ConnectRPC, background workers, and CLI commands identically.
- **Check compile-time satisfaction at the wiring or adapter boundary** using
  `var _ order.Store = (*storage.OrderRepository)(nil)` so signature drift fails the
  build immediately.
