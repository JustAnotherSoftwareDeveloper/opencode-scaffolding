# Enterprise HTTP, RPC, DB, And CLI Testing

Verify Enterprise Go services and CLIs against real routing, wire serialization,
PostgreSQL schemas, and Cobra command trees without global state or brittle mock
layers.

## `chi/v5` HTTP Handler And Router Testing

Test HTTP handlers through the real `chi.NewRouter()` (including middleware, URL
parameter extraction, and RFC 9457 error formatting) so path-parameter bugs and
middleware ordering mistakes surface immediately:

- **Fast in-process handler checks with `httptest.NewRecorder()`:** Mount the route on
  `r := chi.NewRouter()` rather than calling the handler function directly when the
  handler reads `chi.URLParam(r, "id")`. Calling a handler directly skips `chi`'s
  `RouteContext` population and leaves URL parameters empty.
- **Full HTTP client/server checks with `httptest.NewTestServer(t, router)` (Go 1.27+):**
  Exercise real request framing, headers, redirects, compression, and timeouts over the
  in-memory network without opening loopback sockets or calling `defer srv.Close()`:

```go
func TestGetOrderRoute(t *testing.T) {
	t.Parallel()

	router := NewRouter(newFakeOrderStore(t))
	srv := httptest.NewTestServer(t, router)

	resp, err := srv.Client().Get("http://example.com/v1/orders/ord-42")
	if err != nil {
		t.Fatalf("GET /v1/orders/ord-42: %v", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		t.Fatalf("status = %d, want %d", resp.StatusCode, http.StatusOK)
	}
}
```

- **Verify negative wire contracts:** Cover unknown JSON fields (`encoding/json/v2`
  strict mode), missing auth tokens, `405 Method Not Allowed`, content-type mismatches,
  and body-size limit rejections (`http.MaxBytesReader`).

## `connectrpc.com/connect/v2` In-Process And Contract Testing

Mount generated `ConnectRPC` v2 handlers onto a local `http.NewServeMux()` (using
`connecthttp.Mount` or the generated `New*Handler` constructor) and call them through
the generated typed client against `httptest.NewTestServer`:

- **Exercise both Connect and gRPC wire protocols when exposed:** Construct clients with
  default Connect protocol and `connect.WithGRPC()` (using `srv.EnableHTTP2 = true` or
  `http.Protocols` with unencrypted HTTP/2 `h2c` for streaming RPCs) to verify
  interceptors, headers, and status-code mapping across protocols.
- **Assert semantic `connect.Code` and `protovalidate` errors:** Inspect failures via
  `connect.CodeOf(err)` (for example, `connect.CodeInvalidArgument`,
  `connect.CodeNotFound`) and verify `connectrpc.com/validate/v2` interceptor rejections
  on malformed protobuf requests rather than matching raw error strings.
- **Keep client/server interceptors wired in tests:** Construct the test server through
  the same production helper that installs validation, auth, and logging interceptors so
  interceptor regressions cannot slip past unit tests.

## `testcontainers-go` PostgreSQL And `goose` Integration Testing

Test `pgx/v5` + `sqlc` queries, constraints, isolation levels, and `goose` embedded
migrations against a real PostgreSQL container—never substitute SQLite for PostgreSQL:

```go
func newPostgresPool(t *testing.T) *pgxpool.Pool {
	t.Helper()
	if testing.Short() {
		t.Skip("skipping postgres integration test in -short mode")
	}

	ctx := t.Context()
	ctr, err := postgres.Run(ctx, "postgres:17-alpine",
		postgres.WithDatabase("app_test"),
		postgres.WithUsername("postgres"),
		postgres.WithPassword("postgres"),
		postgres.BasicWaitStrategies(),
	)
	if err != nil {
		t.Fatalf("start postgres container: %v", err)
	}
	testcontainers.CleanupContainer(t, ctr)

	dsn, err := ctr.ConnectionString(ctx, "sslmode=disable")
	if err != nil {
		t.Fatalf("connection string: %v", err)
	}
	runGooseMigrations(t, dsn)

	pool, err := pgxpool.New(ctx, dsn)
	if err != nil {
		t.Fatalf("pgxpool.New: %v", err)
	}
	t.Cleanup(pool.Close)
	return pool
}
```

- **Amortize container startup cleanly:** Start one PostgreSQL container in `TestMain`
  per database package and create an isolated database or schema per test (or wrap
  single-connection tests in a rolled-back `pgx.Tx`) so dozens of repository tests run
  in parallel in a few seconds.
- **Verify migrations up and down:** Run real `goose.Up` migrations from the embedded
  `fs.FS` during test bootstrap, and include at least one dedicated test asserting
  reversible `goose.Down` + `goose.Up` idempotency on the latest migration.
- **Mandatory `PARTIAL` reporting when Docker is unavailable:** If the execution
  environment lacks a reachable Docker or Podman daemon, never silently report full
  verification as `COMPLETE`. Record which `testcontainers-go` suites could not execute
  and report `PARTIAL` status honestly alongside the unit suites that passed.

## Constructor-Injected Cobra (`v1.10+`) CLI Testing

When a CLI follows constructor-injected Cobra best practices (zero package-level
`var rootCmd` and zero `init()` flag registration), every subcommand runs in parallel
in-process tests with complete I/O isolation:

```go
func TestExportCommand(t *testing.T) {
	t.Parallel()

	var stdout, stderr bytes.Buffer
	cmd := NewRootCmd(Deps{
		Store: newFakeStore(t),
		Now:   fixedClock,
	})
	cmd.SetIn(strings.NewReader("input payload\n"))
	cmd.SetOut(&stdout)
	cmd.SetErr(&stderr)
	cmd.SetArgs([]string{"export", "--format", "json"})

	if err := cmd.ExecuteContext(t.Context()); err != nil {
		t.Fatalf("ExecuteContext error = %v (stderr=%q)", err, stderr.String())
	}
	assertGolden(t, "export_json", stdout.Bytes())
	if stderr.Len() != 0 {
		t.Errorf("unexpected stderr: %q", stderr.String())
	}
}
```

- **Test exit-code mapping explicitly:** Verify that `SilenceUsage: true` and
  `SilenceErrors: true` keep error formatting centralized in the exit-code mapper (for
  example, usage/flag errors returning exit code `2`, domain failures returning `1`,
  interrupts returning `130`) without printing duplicate error banners.
- **Separate stdout from stderr strictly:** Assert machine-readable output (`--json`,
  YAML, piped payloads) lands exclusively on `OutOrStdout()` while diagnostics, progress
  lines, and errors stay on `ErrOrStderr()`.
- **Add one thin subprocess smoke test:** Compile the `cmd/<cli>` binary once in
  `TestMain` (into `t.TempDir()`) and run `exec.CommandContext` for 2–3 end-to-end
  checks covering `os.Args`, real process exit codes, `SIGINT` shutdown, and
  `--version` metadata.
