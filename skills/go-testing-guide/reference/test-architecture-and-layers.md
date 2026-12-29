# Test Architecture And Layers

Design Go test suites around fast, hermetic unit verification backed by targeted real
integration tests at external boundaries. For code-level test craft (table-driven
`t.Run` subtests, `t.Helper()`, `t.Cleanup()`, `t.Context()`, `t.Parallel()`, and
handwritten fakes), load `go-style-guide` and consult
`go-style-guide -> reference/testing-best-practices.md`.

## Test Layering And Execution Tiers

Partition tests by execution speed and external runtime dependencies so local inner loops
stay sub-second while CI catches real wire and storage defects:

- **Tier 1 — Fast unit and in-process tests (default `go test -race ./...`):**
  Pure domain logic, parsers, state machines, `testing/synctest` concurrency harnesses,
  in-process `httptest` handlers, constructor-injected CLI commands, and verified
  in-memory fakes. Run without Docker, network access, or external binaries.
- **Tier 2 — Boundary integration tests (`testcontainers-go` or `envtest`):**
  Real SQL queries/migrations against PostgreSQL, message broker consumers, and
  Kubernetes reconcilers against `envtest` (`etcd` + `kube-apiserver`). Guard with
  `testing.Short()` or an explicit `//go:build integration` tag so developers can run
  fast unit loops cleanly.
- **Tier 3 — End-to-end and cluster tests (`kind`, live binaries):**
  Full compiled binary smoke tests, multi-component workflows, and `kind` Kubernetes
  clusters exercising garbage collection, RBAC, admission webhooks, and pod lifecycles.
  Isolate behind `//go:build e2e` so `go test ./...` never silently flakes on missing
  cluster credentials.

### Choosing `testing.Short()` Versus Build Tags

- **Use `if testing.Short() { t.Skip("skipping integration test in -short mode") }`**
  when integration tests compile with zero extra dependencies and developers expect
  `go test ./...` to run the full suite unless `-short` is passed.
- **Use `//go:build integration` or `//go:build e2e`** when tests pull heavy harness
  packages, require explicit cluster/environment setup, or need separate CI jobs
  (`go test -race -tags=integration ./...`).
- **Keep build-tagged tests compiled in CI:** Ensure every tagged package compiles and
  runs in at least one CI job so tagged tests never rot silently.

## Black-Box Versus White-Box Test Packages

- **Default to external test packages (`package foo_test`)** for exported libraries,
  HTTP/RPC handlers, and service facades. External packages enforce testing through the
  public API, catch awkward exported signatures early, and prevent circular test imports
  between sibling packages.
- **Use internal test packages (`package foo`)** selectively when verifying complex
  unexported algorithms, state-machine invariants, or white-box recovery paths.
- **Bridge narrowly with `export_test.go`:** When an external `package foo_test` needs
  one internal seam (for example, swapping a package-internal clock or inspecting an
  unexported buffer size), expose only that seam in `export_test.go` inside `package foo`.
  Files ending in `_test.go` are excluded from production builds automatically.

## Assertions, Fakes, And Mock Discipline

- **Greenfield default:** Use stdlib `testing` error checks (`t.Errorf`/`t.Fatalf`) plus
  `github.com/google/go-cmp/cmp` (`cmp.Diff(want, got)`) for structural diffs. This
  minimizes dependency bloat and keeps failure diagnostics legible.
- **Brownfield parity:** Preserve `github.com/stretchr/testify/require` (for
  preconditions) and `github.com/stretchr/testify/assert` (for independent checks) when
  a repository already uses them. Avoid introducing `testify/suite` in greenfield code
  because it obscures subtest parallelism and `t.Cleanup` scoping; preserve existing
  suites only in brownfield codebases.
- **Verify fakes against shared contract suites:** When a domain port (for example,
  `OrderStore`) has both an in-memory fake for Tier 1 tests and a real PostgreSQL
  implementation for Tier 2 tests, run one shared contract test function against both so
  fake semantics cannot drift from production behavior.

```go
func RunOrderStoreContract(t *testing.T, newStore func(t *testing.T) OrderStore) {
	t.Helper()

	t.Run("duplicate id returns conflict", func(t *testing.T) {
		store := newStore(t)
		if err := store.Create(t.Context(), Order{ID: "ord-1"}); err != nil {
			t.Fatalf("first Create: %v", err)
		}
		if err := store.Create(t.Context(), Order{ID: "ord-1"}); !errors.Is(err, ErrConflict) {
			t.Fatalf("second Create err = %v, want %v", err, ErrConflict)
		}
	})
}
```

- **Avoid brittle generated mock sprawl:** Prefer handwritten stateful fakes over
  call-order mock expectations (`gomock`, `mockery`) that break on valid refactors such
  as batching or reordering read queries.

## `TestMain` Lifecycle Hygiene

Use `func TestMain(m *testing.M)` strictly for package-wide resources that are too
expensive to recreate per test (a shared `testcontainers-go` PostgreSQL instance, an
`envtest.Environment` control plane, or `goleak.VerifyTestMain(m)`):

- **Always run teardown before exiting:** Never call `os.Exit(m.Run())` directly when
  `defer` cleanup is registered—`os.Exit` skips deferred functions. Wrap execution in a
  helper function returning an `int` exit code:

```go
func TestMain(m *testing.M) {
	os.Exit(runTests(m))
}

func runTests(m *testing.M) int {
	stop, err := startSharedEnv()
	if err != nil {
		fmt.Fprintf(os.Stderr, "start env: %v\n", err)
		return 1
	}
	defer stop()
	return m.Run()
}
```

- **Isolate mutable state per test inside a shared `TestMain` fixture:** Share the
  running database container or `envtest` API server across the package, but give each
  test its own database schema, rolled-back transaction, or unique Kubernetes namespace
  so `t.Parallel()` remains safe.
