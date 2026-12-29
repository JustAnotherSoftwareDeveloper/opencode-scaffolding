# Testing Best Practices

Code-level Go unit testing craft shared across Enterprise Go and Cloud-Native Go. For
test suite architecture, `-race`/`testing/synctest` concurrency harnesses, benchmarks,
fuzzing, `testcontainers-go`, and `envtest`/`kind` setup, load `go-testing-guide` and
see `go-testing-guide -> reference/test-architecture-and-layers.md`.

## Table-Driven Tests And `t.Parallel()` Isolation

Structure unit tests around named subtests in a table so adding a regression case takes
one struct entry and failures pinpoint the exact case name:

```go
func TestParsePort(t *testing.T) {
	t.Parallel()

	tests := []struct {
		name    string
		input   string
		want    uint16
		wantErr error
	}{
		{name: "valid http", input: "80", want: 80},
		{name: "zero rejected", input: "0", wantErr: ErrInvalidPort},
		{name: "overflow rejected", input: "70000", wantErr: ErrInvalidPort},
	}

	for _, tc := range tests {
		t.Run(tc.name, func(t *testing.T) {
			t.Parallel()

			got, err := ParsePort(tc.input)
			if !errors.Is(err, tc.wantErr) {
				t.Fatalf("ParsePort(%q) error = %v, want %v", tc.input, err, tc.wantErr)
			}
			if got != tc.want {
				t.Errorf("ParsePort(%q) = %d, want %d", tc.input, got, tc.want)
			}
		})
	}
}
```

- **Loop variable scoping:** Go 1.22+ gives each `for` iteration its own loop variable,
  so `tc := tc` rebinding inside `for _, tc := range tests` is obsolete. Still ensure
  each case constructs its own mutable fixtures (maps, slices, fakes) before calling
  `t.Parallel()`.
- **Skip `t.Parallel()` when mutating process-global state:** Tests using `t.Setenv` or
  `t.Chdir` (Go 1.24+) must stay sequential — `testing` panics if combined with
  `t.Parallel()`.

## Test Helpers, `t.Cleanup()`, `t.TempDir()`, And `t.Context()`

- **Always call `t.Helper()` first** inside shared test helper functions so assertion
  failures report the calling test's file and line number instead of the helper body.
- **Register teardown with `t.Cleanup(...)`:** Prefer `t.Cleanup` over returning a
  manual `cleanup func()` closure; `t.Cleanup` runs in LIFO order even when a test calls
  `t.Fatal`.
- **Isolate filesystem and cancellation:** Use `t.TempDir()` for scratch files (never
  `/tmp` with hardcoded paths) and Go 1.24+ `t.Context()` instead of
  `context.Background()`. `t.Context()` cancels automatically just before `t.Cleanup`
  executes, ensuring background goroutines receive shutdown signals cleanly.

```go
func newTestStore(t *testing.T) *Store {
	t.Helper()
	s, err := OpenStore(t.Context(), t.TempDir())
	if err != nil {
		t.Fatalf("OpenStore: %v", err)
	}
	t.Cleanup(func() {
		if err := s.Close(); err != nil {
			t.Errorf("close store: %v", err)
		}
	})
	return s
}
```

## Assertions And Error Verification

- **Use `got, want` ordering consistently** in failure messages:
  `t.Errorf("Func(%v) = %v, want %v", in, got, want)`.
- **Use `t.Fatalf` for preconditions, `t.Errorf` for independent checks:** Stop early
  with `t.Fatalf` when a nil result or failed setup would cause subsequent lines to
  panic; use `t.Errorf` for independent field checks so one run surfaces all mismatches.
- **Diff complex structs with `google/go-cmp/cmp`:** Print `cmp.Diff(want, got)` for
  nested structs and slices instead of `reflect.DeepEqual`. Preserve
  `testify/require` and `testify/assert` in brownfield repositories already using them.
- **Inspect errors semantically:** Assert sentinel errors with `errors.Is` and typed
  errors with `errors.AsType` (Go 1.26+) or `errors.As` rather than matching brittle
  full error strings unless exact wire text is part of the contract.

## Verified Handwritten Fakes Over Mock Sprawl

- Define narrow consumer interfaces and implement small, stateful in-memory fakes (with
  explicit fault-injection fields when needed) rather than generating call-order mocks
  that break on harmless refactors.
- Inject deterministic dependencies (`now func() time.Time`, `io.Reader`/`io.Writer`
  streams, `rand.Source`) into constructors so unit tests execute instantly without
  `time.Sleep`.
- When writing microbenchmarks at the code level, use Go 1.24+ `for b.Loop() { ... }`
  so setup/teardown stays excluded from timing and compiler dead-code elimination does
  not discard results.
