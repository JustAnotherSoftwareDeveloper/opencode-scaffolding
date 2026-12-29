# Anti-LLM-Slop Patterns

Contrastive catalog of 20 recurring LLM-generated Go anti-patterns. Reject these during
authoring and code review.

## 1. Package-Level Cobra `var rootCmd` And `init()` Flag Registration

- **Reject:** Declaring global `var rootCmd = &cobra.Command{...}`, package-level flag
  variables (`var cfgFile string`), mutating flags in `func init()`, printing directly
  to `os.Stdout`, or calling `os.Exit(1)` inside `Run` (breaks parallel CLI tests and
  couples subcommands through hidden globals).
- **Replace with:** Constructor-injected command trees (`NewRootCmd(deps) *cobra.Command`),
  local option structs bound inside constructors, `RunE` with `SilenceUsage: true` and
  `SilenceErrors: true` mapping errors to exit codes in `main`, and injected streams
  via `cmd.InOrStdin()`, `cmd.OutOrStdout()`, and `cmd.ErrOrStderr()`.

## 2. Fire-And-Forget Goroutines

- **Reject:** Spawning `go sendAuditEvent(ev)` inside an HTTP handler or library method
  with no cancellation context, no wait handle, and no error channel.
- **Replace with:** Synchronous execution by default, or explicit lifecycle ownership
  with `errgroup.WithContext`, `sync.WaitGroup`, and bounded shutdown timeouts.

## 3. Ignoring Errors Or Logging And Returning The Same Error

- **Reject:** `_ = f.Close()`, `_ = json.Unmarshal(b, &v)`, or logging `slog.Error(...)`
  and immediately returning `err` at every call layer.
- **Replace with:** Handle errors once — either wrap and return (`fmt.Errorf("...: %w",
  err)`) or handle and log at the boundary; join write-side `Close()` errors with
  `errors.Join`.

## 4. Storing `context.Context` In Structs Or Replacing Caller Context

- **Reject:** `type Client struct { ctx context.Context }` or calling
  `context.Background()` inside a repository/service helper when the caller passed
  `ctx`.
- **Replace with:** `ctx context.Context` as the first parameter on every I/O or
  cancellable method, propagated end to end (using `context.WithoutCancel(ctx)` with an
  explicit timeout only for bounded post-cancellation cleanup).

## 5. Unbounded `http.Server` And `http.Client` Timeouts

- **Reject:** `http.ListenAndServe(":8080", mux)` or `&http.Client{}` / `http.Get(url)`
  (zero timeouts allow slowloris stalls and hung sockets to exhaust file descriptors).
- **Replace with:** Explicit `http.Server` (`ReadHeaderTimeout`, `ReadTimeout`,
  `WriteTimeout`, `IdleTimeout`) and configured `*http.Client` (`Timeout` plus transport
  dial/TLS/idle timeouts) with `http.NewRequestWithContext`.

## 6. Premature Producer-Side Interfaces And Java-Style Naming

- **Reject:** Exporting `type IUserRepository interface { ... }` beside its only
  implementation, `GetName()` getters, `NewOrderServiceFactory()`, or `util`/`common`
  packages.
- **Replace with:** Concrete structs returned from constructors, small 1–3 method
  consumer-side interfaces, `Name()` accessors without `Get`, and domain-named packages.

## 7. `init()` Side Effects And Mutable Package Globals

- **Reject:** Opening database pools, loading config files, or registering HTTP routes
  on `http.DefaultServeMux` inside `func init()` and storing them in `var db *sql.DB`.
- **Replace with:** Explicit `New*` constructors wired in `main` (or an explicit
  composition function) with zero hidden package state.

## 8. Embedding `sync.Mutex` Or Copying Locks By Value

- **Reject:** `type Cache struct { sync.Mutex; items map[string]Item }` (exposes
  `Lock`/`Unlock` on the public API) or passing structs holding `sync.Mutex` /
  `sync.WaitGroup` by value.
- **Replace with:** Unexported `mu sync.Mutex` field and consistent pointer receivers on
  the owning type.

## 9. Returning Typed-Nil Pointers As `error`

- **Reject:** Declaring `var verr *ValidationError` and returning `verr` directly from
  a function returning `error` (produces a non-nil `error` interface holding a nil
  pointer).
- **Replace with:** Return untyped `nil` explicitly when no error occurred.

## 10. Comparing Wrapped Errors With `==` Or Bare Type Assertions

- **Reject:** `if err == ErrNotFound` or `if e, ok := err.(*APIError); ok` (breaks as
  soon as any layer wraps the error with `%w`).
- **Replace with:** `errors.Is(err, ErrNotFound)` and `errors.AsType` (Go 1.26+) or
  `errors.As`.

## 11. `defer` Inside Loops And Undrained `http.Response.Body`

- **Reject:** Opening files or HTTP responses inside a `for` loop with `defer f.Close()`
  (leaks descriptors until the enclosing function exits) or ignoring `resp.Body.Close()`.
- **Replace with:** Extract the per-iteration work into a helper function so `defer`
  runs every iteration, and drain/close `resp.Body` immediately after checking `err`.

## 12. `filepath.Join` Path-Traversal Checks Instead Of `os.Root`

- **Reject:** Validating untrusted relative paths with `filepath.Clean` +
  `strings.HasPrefix(fullPath, baseDir)` (vulnerable to prefix collisions, symlinks, and
  TOCTOU races).
- **Replace with:** Go 1.24+ `os.OpenRoot(baseDir)` for kernel-enforced directory
  confinement.

## 13. Magic Channel Buffers And Receiver-Side `close`

- **Reject:** `make(chan Job, 100)` with no backpressure analysis, closing channels
  from a consumer goroutine (causes send-on-closed-channel panics), or blocking channel
  ops without `<-ctx.Done()`.
- **Replace with:** Channel sizes `0` or `1` unless a larger buffer is documented and
  measured, sender-only `close`, and `select` guarding every blocking send/receive with
  `<-ctx.Done()`.

## 14. `time.Sleep` In Tests And Missing `t.Helper()` / `t.Context()`

- **Reject:** `time.Sleep(200 * time.Millisecond)` waiting for async goroutines,
  `context.Background()` inside tests, hardcoded `/tmp/test.db` paths, or test helpers
  missing `t.Helper()`.
- **Replace with:** Injectable clocks/fakes, `t.Context()`, `t.TempDir()`, `t.Cleanup`,
  `t.Helper()`, and `testing/synctest` (see `go-testing-guide`).

## 15. Pre-1.24 Boilerplate And Legacy Third-Party Wrappers

- **Reject:** `interface{}` instead of `any`, custom `ptr` helper functions instead of
  Go 1.26+ `new(expr)`, `for i := 0; i < b.N; i++` instead of Go 1.24+ `for b.Loop()`,
  or importing `go.uber.org/atomic` when stdlib `sync/atomic` typed wrappers suffice.
- **Replace with:** Modern Go 1.24–1.27 stdlib primitives matching the repository's
  `go.mod` floor.

## 16. Loop String `+=` And `fmt.Sprintf("%s:%d")` For Addresses

- **Reject:** Concatenating strings with `s += part` inside loops or building addresses
  with `fmt.Sprintf("%s:%d", host, port)` (breaks IPv6 literals like `::1`).
- **Replace with:** `strings.Builder` (with `Grow`), `strconv`, and `net.JoinHostPort`.

## 17. `float64` Money And `==` On `time.Time`

- **Reject:** Storing prices or balances in `float64` or comparing timestamps with
  `t1 == t2` (fails when monotonic clock readings or locations differ).
- **Replace with:** Integer minor units or decimal types for money, and `t1.Equal(t2)`
  with `.UTC()` normalization at storage/wire edges.

## 18. Using `panic` For Operational Control Flow

- **Reject:** Panicking on invalid user input, missing config keys, or failed RPCs and
  catching with `recover()` in callers.
- **Replace with:** Explicit `error` return values; reserve `panic` for impossible
  programmer invariants and recover only at top-level goroutine/server boundaries.

## 19. Uncloned Boundary Slices/Maps And Ignoring `encoding/json/v2` Strictness

- **Reject:** Storing caller-passed slices or maps directly (`c.hosts = hosts`),
  exposing internal slices from getters, or assuming Go 1.27+ `encoding/json/v2`
  silently accepts duplicate JSON keys and invalid UTF-8 like v1.
- **Replace with:** `slices.Clone`/`maps.Clone` at boundaries and explicit v2 decoding
  contracts (separate transport DTOs from domain types).

## 20. Heavyweight DI Frameworks Or Mock-Framework Sprawl

- **Reject:** Introducing reflection-based DI containers or auto-generated call-order
  mocks for every internal package.
- **Replace with:** Plain Go constructors in `main` and small handwritten fakes over
  narrow consumer interfaces.
