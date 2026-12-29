# Benchmarks, Fuzzing, And Profiling

Measure performance changes with statistically sound Go 1.24+ `b.Loop()` benchmarks and
`benchstat`, and harden parsers and protocol boundaries with native `testing.F` fuzzing.

## Modern Microbenchmarks With `b.Loop()` (Go 1.24+)

Write all new Go 1.24+ benchmarks using `for b.Loop() { ... }` instead of manual
`for i := 0; i < b.N; i++` loops:

```go
func BenchmarkParseHeader(b *testing.B) {
	input := []byte("X-Trace-Id: 4bf92f3577b34da6a3ce929d0e0e4736\r\n")
	b.ReportAllocs()

	for b.Loop() {
		_, err := ParseHeader(input)
		if err != nil {
			b.Fatal(err)
		}
	}
}
```

- **Automatic timer boundaries:** `b.Loop()` resets the benchmark timer on its first
  iteration and stops it when returning `false`, automatically excluding setup before the
  loop and teardown after it.
- **Built-in DCE protection:** Inside the literal `for b.Loop() { ... }` body, the
  compiler keeps call arguments, results, and assigned variables alive automatically—no
  package-level `sink` variable hacks needed. Write the condition literally as
  `b.Loop()` and avoid wrapping it in helper abstractions that hide the loop body from
  the compiler.
- **Single function execution:** Unlike `b.N` loops (which re-invoke the entire
  `Benchmark*` function multiple times to ramp up `b.N`), `b.Loop()` executes the
  benchmark function once per measurement, avoiding repeated expensive fixture setup.
  Never mix `b.Loop()` and a `b.N` loop in the same benchmark.
- **Throughput and custom metrics:** Call `b.SetBytes(int64(len(input)))` for byte
  pipelines and `b.ReportMetric(val, "items/op")` after `for b.Loop()` completes (where
  `b.N` holds the final iteration count). Use `b.RunParallel` to measure contended
  concurrent paths.

## Statistical Comparison With `benchstat`

Single benchmark runs lie because of CPU frequency scaling, turbo boost, and background
noise. Never judge an optimization from one `-count=1` sample:

```sh
go test -run='^$' -bench=BenchmarkParseHeader -benchmem -count=10 ./... > old.txt
# apply change
go test -run='^$' -bench=BenchmarkParseHeader -benchmem -count=10 ./... > new.txt
go tool benchstat old.txt new.txt
```

- **Pass `-run='^$'`:** Skips unit tests so benchmark output stays clean and fast.
- **Require `-count=6` to `-count=10`:** Gives `benchstat` (`golang.org/x/perf/cmd/benchstat`,
  tracked via `go get -tool`) enough samples to compute p-values and confidence
  intervals. Treat deltas marked `~` (not statistically significant) as noise.
- **Always include `-benchmem`:** Track `B/op` and `allocs/op` alongside `ns/op`; heap
  allocations directly drive GC CPU overhead in production services.

## Allocation Regression Assertions

For hot-path functions with a strict zero-allocation contract, pair benchmarks with a
unit test using `testing.AllocsPerRun`:

```go
func TestFormatKeyZeroAllocs(t *testing.T) {
	buf := make([]byte, 0, 64)
	allocs := testing.AllocsPerRun(100, func() {
		buf = AppendKey(buf[:0], "tenant", 42)
	})
	if allocs != 0 {
		t.Fatalf("AppendKey allocs = %v, want 0", allocs)
	}
}
```

- **Gotcha — keep sequential and guard against `-race`:** `testing.AllocsPerRun` panics
  if called concurrently with other tests (never combine with `t.Parallel()`), and
  `-race` instrumentation or active debuggers can skew allocation counts. Gate strict
  `AllocsPerRun` checks behind a `!race` build-tagged `_test.go` file when `-race`
  instrumentation interferes.

## Native Fuzzing With `testing.F`

Add fuzz targets to every untrusted-input boundary: parsers, decoders, HTTP/RPC
validators, path sanitizers, compression/framing codecs, and state-machine transitions.

```go
func FuzzDecodeFrame(f *testing.F) {
	f.Add([]byte{0x01, 0x00, 0x04, 't', 'e', 's', 't'})
	f.Add([]byte{})

	f.Fuzz(func(t *testing.T, data []byte) {
		frame, err := DecodeFrame(data)
		if err != nil {
			return
		}
		encoded, err := EncodeFrame(frame)
		if err != nil {
			t.Fatalf("re-encode valid frame failed: %v", err)
		}
		roundTrip, err := DecodeFrame(encoded)
		if err != nil {
			t.Fatalf("decode re-encoded frame failed: %v", err)
		}
		if !bytes.Equal(frame.Payload, roundTrip.Payload) {
			t.Fatalf("round-trip payload mismatch")
		}
	})
}
```

- **Commit `testdata/fuzz/<FuzzName>/` regressions:** When `go test -fuzz=FuzzDecodeFrame -fuzztime=30s`
  discovers a crash or invariant violation, Go writes the minimized failing input under
  `testdata/fuzz/FuzzDecodeFrame/`. Commit that corpus file—ordinary `go test ./...`
  replays every seed in `f.Add` and `testdata/fuzz/` automatically in CI without running
  the mutation engine.
- **Check invariants, not only panics:** Assert round-trip properties (`Decode(Encode(x)) == x`),
  differential equivalence against a simple reference oracle, bounded output size
  (preventing decompression bombs), and error consistency.
- **Keep fuzz closures fast and self-contained:** Avoid disk I/O, network sockets, or
  unbounded goroutine spawning inside `f.Fuzz`; mutations execute thousands of times per
  second. Remember that `go test -fuzz` accepts only a regex matching a single fuzz
  target per invocation.

## Profiling Directly From Benchmarks

When a benchmark regresses in CPU time or allocations, capture profiles straight from
`go test` rather than guessing:

```sh
go test -run='^$' -bench=BenchmarkParseHeader -benchtime=5s \
  -cpuprofile=cpu.prof -memprofile=mem.prof -trace=trace.out ./internal/codec
go tool pprof -top -alloc_space mem.prof
go tool pprof -top -cum cpu.prof
```

- Add `-mutexprofile=mutex.prof` or `-blockprofile=block.prof` on `b.RunParallel`
  benchmarks to pinpoint lock contention or channel stalls.
- Remove generated `*.prof`, `trace.out`, and `*.test` binaries before committing (or
  write them to `t.TempDir()` / `/tmp`).
