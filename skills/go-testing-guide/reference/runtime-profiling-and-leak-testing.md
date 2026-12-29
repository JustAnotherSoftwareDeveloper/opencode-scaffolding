# Runtime Profiling And Leak Testing

Catch leaked goroutines, hidden tail-latency stalls, and memory-ceiling regressions in
automated tests using `go.uber.org/goleak`, Go 1.26+/1.27+ `goroutineleak` profiles,
Go 1.25+ `runtime/trace.FlightRecorder`, and `GOMEMLIMIT` stress tests.

## Goroutine Leak Detection With `go.uber.org/goleak` (`v1.3+`)

Add `go.uber.org/goleak` (`v1.3+`) to packages that spawn worker pools, network
servers, reconcilers, or background refresh loops so leaked goroutines fail tests
immediately:

```go
func TestMain(m *testing.M) {
	goleak.VerifyTestMain(m)
}
```

- **Package-level vs. per-test checks:**
  - Use `goleak.VerifyTestMain(m)` as the default for concurrency-heavy packages—it
    allows parallel subtests while verifying zero stray goroutines remain when the
    package exits.
  - Use `defer goleak.VerifyNone(t, goleak.IgnoreCurrent())` inside a single sequential
    test to isolate which specific test leaked a goroutine. Never combine
    `goleak.VerifyNone(t)` with `t.Parallel()` because sibling parallel tests look like
    unexpected goroutines.
- **Filter narrowly with `v1.3+` options:** Start with bare `goleak.VerifyTestMain(m)`
  and never ignore broad stdlib frames like `internal/poll.runtime_pollWait` (which
  masks leaked TCP/HTTP socket goroutines). When a third-party dependency intentionally
  keeps a background goroutine (for example, a driver connection opener), pass
  `goleak.IgnoreTopFunction(...)` or `goleak.IgnoreAnyFunction(...)` (`v1.3+`) scoped
  to that specific third-party frame with an inline comment explaining why.
- **`testing.runFuzzing` fuzzing caveat:** Go's native fuzzing harness spawns internal
  coordinator goroutines (`testing.runFuzzing`) that remain active during fuzz
  execution. Upgrade to `goleak` `v1.3+` (which handles `testing.runFuzzing` cleanly)
  and avoid running `goleak.VerifyNone(t)` inside tight `f.Fuzz(...)` iteration bodies
  where stack-dump overhead destroys fuzz throughput.

## Runtime `goroutineleak` Profile (Go 1.26+/1.27+)

`goleak` detects goroutines still alive at test exit, but cannot easily distinguish an
intentionally long-lived worker from a goroutine permanently stuck on an unreachable
channel or mutex during a running soak test. Go's runtime **`goroutineleak`** profile
uses garbage-collector reachability to identify goroutines that can **never** be
unblocked:

- **Enablement threshold:** In **Go 1.26**, opt in with
  `GOEXPERIMENT=goroutineleakprofile go test ./...`. In **Go 1.27+**, `goroutineleak`
  is a predefined `runtime/pprof` profile accessible via `pprof.Lookup("goroutineleak")`.
- **Assert zero leaked goroutines in soak or integration tests:**

```go
func assertNoGoroutineLeaks(t *testing.T) {
	t.Helper()
	prof := pprof.Lookup("goroutineleak")
	if prof == nil {
		t.Skip("goroutineleak profile unavailable in this runtime")
	}
	var buf bytes.Buffer
	// debug=1 emits leaked goroutine stacks only; debug=2 dumps all goroutines too.
	if err := prof.WriteTo(&buf, 1); err != nil {
		t.Fatalf("write goroutineleak profile: %v", err)
	}
	if prof.Count() > 0 {
		t.Fatalf("detected %d leaked goroutines:\n%s", prof.Count(), buf.String())
	}
}
```

- **Combine both tools:** Use `testing/synctest` for fast unit concurrency tests
  (bubbles panic immediately on leaks), `goleak.VerifyTestMain` for package-exit
  hygiene, and `goroutineleak` profiles for long-running integration/soak verification
  where background workers legitimately stay running.

## Failure Snapshots With `runtime/trace.FlightRecorder` (Go 1.25+)

Full execution traces (`-trace=trace.out`) generate gigabytes of data during long
stress or integration runs. Go 1.25+ `runtime/trace.FlightRecorder` maintains a
low-overhead in-memory ring buffer of recent runtime events and writes a trace snapshot
**only when a test fails or breaches a latency SLO**:

```go
func TestTailLatencyWithFlightRecorder(t *testing.T) {
	fr := trace.NewFlightRecorder(trace.FlightRecorderConfig{
		MinAge:   5 * time.Second,
		MaxBytes: 4 << 20, // 4 MiB ring buffer
	})
	if err := fr.Start(); err != nil {
		t.Fatalf("start flight recorder: %v", err)
	}
	t.Cleanup(fr.Stop)

	start := time.Now()
	err := runWorkload(t.Context())
	elapsed := time.Since(start)

	if err != nil || elapsed > 500*time.Millisecond {
		tracePath := filepath.Join(t.TempDir(), "failure-trace.out")
		if f, ferr := os.Create(tracePath); ferr == nil {
			_, _ = fr.WriteTo(f)
			_ = f.Close()
			t.Logf("wrote flight recorder snapshot to %s (inspect with: go tool trace %s)", tracePath, tracePath)
		}
		t.Fatalf("workload failed or exceeded budget: err=%v elapsed=%v", err, elapsed)
	}
}
```

- **Single active recorder constraint:** At most one `FlightRecorder` may be active per
  test process at a time—run `FlightRecorder`-instrumented stress tests sequentially
  (without `t.Parallel()`) or manage one shared recorder in `TestMain`.
- **Upload failure traces as CI artifacts:** When running soak tests in CI, write
  failure snapshots to a configured artifact directory (for example, `os.Getenv("TEST_ARTIFACT_DIR")`)
  so postmortem inspection with `go tool trace` works without reproducing the flake.

## Memory-Ceiling Stress Tests Under `GOMEMLIMIT`

For caches, proxies, and stream processors that must degrade gracefully under container
memory limits rather than OOM-killing:

- **Exercise soft limits in isolated subprocess or dedicated stress tests:** Run a
  `//go:build stress` test with a tight ceiling (`GOMEMLIMIT=64MiB`) or scoped
  `debug.SetMemoryLimit(64 << 20)` (restoring the previous limit in `t.Cleanup`).
- **Verify backpressure and GC health together:** Assert that bounded queues/caches
  evict or shed load before heap live bytes exceed the budget **and** that GC CPU
  fraction (`runtime/metrics` `/cpu/classes/gc/total:cpu-seconds` divided by
  `/cpu/classes/total:cpu-seconds`, or `runtime.MemStats.GCCPUFraction`) stays below
  a thrashing ceiling rather than spinning continuously at 99% GC CPU.
- **Avoid mutating `debug.SetMemoryLimit` in parallel tests:** `debug.SetMemoryLimit`
  is process-global; run memory-ceiling tests sequentially or inside a dedicated
  subprocess with `GOMEMLIMIT` set in `cmd.Env`.
