# Profiling, Tracing, And Zero-Alloc

Instrument Cloud-Native Go services for low-overhead continuous profiling, on-demand
tail-latency capture with `runtime/trace.FlightRecorder`, live goroutine-leak
diagnosis, compiler escape analysis, and disciplined hot-path allocation budgets.

For test-time `goleak`, `goroutineleak` assertions, and `FlightRecorder` failure
snapshots, load `go-testing-guide` and see
`go-testing-guide -> reference/runtime-profiling-and-leak-testing.md`. For `b.Loop()`
microbenchmarks and `benchstat`, see
`go-testing-guide -> reference/benchmarks-fuzzing-and-profiling.md`. For `sync.Pool`
code-level safety guards, load `go-style-guide` and see
`go-style-guide -> reference/cloud-native-and-systems-style.md`.

## Loopback-Only `net/http/pprof` Exposure

Never import `_ "net/http/pprof"` in a production binary that serves untrusted traffic
on `http.DefaultServeMux`—doing so silently exposes CPU profiles, heap dumps
(potentially containing secrets in memory), stack traces, and expensive blocking
endpoints on the public port.

Register `pprof` handlers explicitly on a dedicated `http.NewServeMux` bound strictly
to loopback (`127.0.0.1:6060`), a private admin Unix socket, or an mTLS-authenticated
internal admin listener:

```go
adminMux := http.NewServeMux()
adminMux.HandleFunc("GET /debug/pprof/", pprof.Index)
adminMux.HandleFunc("GET /debug/pprof/cmdline", pprof.Cmdline)
adminMux.HandleFunc("GET /debug/pprof/profile", pprof.Profile)
adminMux.HandleFunc("GET /debug/pprof/symbol", pprof.Symbol)
adminMux.HandleFunc("GET /debug/pprof/trace", pprof.Trace)

adminSrv := &http.Server{
	Addr:              "127.0.0.1:6060",
	Handler:           adminMux,
	ReadHeaderTimeout: 5 * time.Second,
}
```

In Kubernetes, operators access the loopback admin port via `kubectl port-forward` or a
same-pod authenticated sidecar without exposing `6060` on a ClusterIP `Service`.

## Continuous Profiling And Profile Selection

Production anomalies rarely reproduce on developer laptops. Run lightweight continuous
profiling (via Pyroscope, Parca, or periodic scrape collectors) with clear awareness of
each profile's cost and meaning:

- **CPU (`profile`):** ~100 Hz sampling; safe to capture continuously in 10–30s windows
  with <1–2% overhead.
- **Heap (`-inuse_space` vs. `-alloc_space` / `-alloc_objects`):** Always inspect both
  views—`-inuse_space` identifies live memory retention and leaks, while `-alloc_space`
  and `-alloc_objects` identify high-churn GC pressure invisible in live heap snapshots.
- **Mutex and Block profiles:** Disabled by default (`0`). Enable modestly in
  production only when diagnosing lock or channel contention (for example,
  `runtime.SetMutexProfileFraction(10)` and `runtime.SetBlockProfileRate(10000)` in
  nanoseconds); setting block rate to `1` captures every blocking event and degrades
  high-concurrency throughput.

## `runtime/trace.FlightRecorder` (Go 1.25+)

Full `runtime/trace` captures generate huge files and cannot run continuously in
production. Go 1.25+ **`runtime/trace.FlightRecorder`** maintains a bounded in-memory
ring buffer of recent execution-trace events so services can snapshot the exact
scheduler, GC, syscall, and network timeline **only when an anomaly occurs**:

```go
fr := trace.NewFlightRecorder(trace.FlightRecorderConfig{
	MinAge:   10 * time.Second,
	MaxBytes: 8 << 20, // 8 MiB ring buffer
})
if err := fr.Start(); err != nil {
	return fmt.Errorf("start flight recorder: %w", err)
}
defer fr.Stop()
```

- **Trigger on real SLO breaches with cooldowns:** When a request exceeds its p99
  latency threshold, encounters a critical error burst, or hits a lock stall, acquire a
  rate-limited gate (for example, at most one dump per 5 minutes via `atomic.Int64`
  timestamp) and stream `fr.WriteTo(f)` asynchronously to local `/tmp` or object
  storage for offline `go tool trace` inspection.
- **Respect the single-recorder limit:** At most one `FlightRecorder` can be active per
  process at a time (though it may coexist with an explicit `trace.Start` call). Manage
  its lifecycle once at process startup and pass a thin trigger callback into handlers.

## Live `goroutineleak` Profiling (Go 1.26+/1.27+)

Traditional `/debug/pprof/goroutine` dumps mix hundreds of healthy idle workers with
leaked goroutines. Go's runtime **`goroutineleak`** profile uses garbage-collector
reachability analysis to report **only goroutines permanently blocked on unreachable
channels, mutexes, or wait primitives**:

- **Runtime threshold:** Predefined out of the box in **Go 1.27+** via
  `runtime/pprof.Lookup("goroutineleak")` (and `/debug/pprof/goroutineleak`); opt in on
  **Go 1.26** by launching the binary with `GOEXPERIMENT=goroutineleakprofile`.
- **Production workflow:** Scrape `/debug/pprof/goroutineleak?debug=1` (or binary
  `debug=0` for `go tool pprof`; note `?debug=2` dumps all live goroutines, not just
  leaked ones) on canary pods, and invoke `WriteTo` before reading
  `pprof.Lookup("goroutineleak").Count()` because `Count()` returns the cached count
  from the last leak-detection GC rather than triggering a fresh scan. Because it
  relies on GC reachability rather than stopping the world permanently, it diagnoses
  real leaks on live traffic without false positives from long-lived worker pools.

## Escape Analysis And Hot-Path Allocation Budgets

Before refactoring code for zero allocations, verify where allocations actually occur
with `-benchmem` and compiler escape analysis:

```sh
go build -gcflags='-m -m' ./internal/proxy
```

Target the four dominant heap-escape causes on network and packet hot paths:

- **Interface boxing:** Passing concrete values to `any`/`io.Reader` parameters whose
  implementations escape (prefer concrete types, typed `slog.Attr`, or `strconv.Append*`
  over `fmt.Sprintf`).
- **Caller-owned destination buffers (`Append*` APIs):** Design encoders, header
  formatters, and key builders as `func AppendKey(dst []byte, ...) []byte` so callers
  reuse stack-allocated `[64]byte` backing arrays (`buf := make([]byte, 0, 64)`) instead
  of allocating a new `[]byte` or `string` per call.
- **Slice growth and unknown capacities:** Pre-size slices and maps when length is
  known (`make([]T, 0, n)`), and avoid capturing large structs inside short-lived
  closures handed to goroutines.
- **Enforce explicit allocation budgets:** Establish clear `allocs/op` ceilings (for
  example, `0` allocs/op for packet header parsing or IP ACL lookups, `<= 2` allocs/op
  for proxy route resolution) and guard them in CI benchmarks before reaching for
  `sync.Pool` or `unsafe`.
