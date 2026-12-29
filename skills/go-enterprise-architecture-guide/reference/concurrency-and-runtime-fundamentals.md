# Concurrency And Runtime Fundamentals

Coordinate service-level request deadlines, graceful shutdown, backpressure shedding,
and container runtime resource limits across Enterprise Go services.

For code-level goroutine ownership, `context.Context` rules, channel sizing, zero-value
mutexes, and typed `sync/atomic`, load `go-style-guide` and consult
`go-style-guide -> reference/concurrency-and-goroutine-lifecycles.md`. For deep GC
tuning, Green Tea GC vector behavior, `pprof` flame graphs, `FlightRecorder`,
`goroutineleak` diagnostics, and zero-allocation hot paths, use
`go-cloud-native-architecture-guide`.

## Service-Level Request Timeouts And Budgets

Enforce a hard deadline at every service entry point (HTTP middleware, ConnectRPC
interceptor, or queue consumer loop) so stalled dependencies cannot hold goroutines
open indefinitely.

- **Propagate one deadline downward:** Pass the inbound `ctx` into `pgx` queries,
  outbound HTTP/RPC calls, and worker helpers so every downstream layer cancels
  together when the client disconnects or the ingress budget expires.
- **Bound post-cancellation cleanup explicitly:** When a handler must flush an audit
  record or commit an outbox handoff after client disconnect, derive a short detached
  deadline with `context.WithTimeout(context.WithoutCancel(ctx), 2*time.Second)` and
  `defer cancel()` rather than falling back to an unbounded `context.Background()`.

## Coordinated Graceful Shutdown

Drive the entire process lifecycle from one root signal context in `main.go` and
coordinate concurrent subsystems (HTTP server, admin/metrics server, background
workers) with `errgroup.WithContext`:

```go
func Serve(ctx context.Context, srv *http.Server, workers func(context.Context) error) error {
	g, gctx := errgroup.WithContext(ctx)

	g.Go(func() error {
		if err := srv.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			return fmt.Errorf("http listen: %w", err)
		}
		return nil
	})

	g.Go(func() error {
		<-gctx.Done()
		shutdownCtx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
		defer cancel()
		return srv.Shutdown(shutdownCtx)
	})

	g.Go(func() error {
		return workers(gctx)
	})

	return g.Wait()
}
```

- **Order teardown cleanly:** Flip `/readyz` to `503` immediately when `SIGTERM`
  arrives (with an optional brief pre-shutdown sleep of 2–5 seconds behind Kubernetes
  Endpoints propagation so in-flight kube-proxy traffic drains before the listener
  closes), drain HTTP/RPC requests with `srv.Shutdown`, wait for worker goroutines to
  return, flush OpenTelemetry exporters, and close `*pgxpool.Pool` last.

## Backpressure And Load Shedding

Go goroutines are cheap to spawn, which makes unbounded concurrency a common failure
mode under traffic spikes:

- **Bound expensive endpoints and fan-out:** Gate CPU-heavy or downstream-limited
  endpoints with a non-blocking semaphore acquire (`select { case sem <- struct{}{}: ... default: ... }`)
  and shed excess requests immediately with `503 Service Unavailable` and a
  `Retry-After` header rather than queueing thousands of blocked goroutines until
  memory runs out.
- **Limit per-request fan-out:** Use `errgroup.WithContext(ctx)` plus
  `g.SetLimit(n)` whenever an aggregator endpoint fetches multiple downstream resources
  in parallel so one request cannot multiply concurrency unboundedly.

## Container Runtime Basics (`GOMAXPROCS` And `GOMEMLIMIT`)

Configure Go's runtime limits cleanly for Linux containers without over-tuning:

- **Container-aware `GOMAXPROCS` (`Go 1.25+`):** Go 1.25+ automatically reads Linux
  cgroup CPU limits and adjusts `GOMAXPROCS` dynamically as container CPU quotas
  change, eliminating CPU throttling spikes without extra libraries. Note two limits:
  (1) setting the `GOMAXPROCS` env var or calling `runtime.GOMAXPROCS` disables
  automatic cgroup tracking, and (2) Go reads Kubernetes CPU *limits*, not CPU
  *requests*. On Go 1.24 containers, set `GOMAXPROCS` explicitly to match the container
  CPU limit (or use `go.uber.org/automaxprocs`).
- **Soft memory ceiling (`GOMEMLIMIT`):** Set `GOMEMLIMIT` to **80%–90%** of the
  container's cgroup memory limit (for example, `GOMEMLIMIT=900MiB` for a `1Gi` pod)
  while keeping `GOGC` at its default (`100`). `GOMEMLIMIT` accounts for Go-managed
  runtime memory (heap, goroutine stacks, and runtime metadata), leaving the remaining
  10%–20% headroom for memory outside the Go runtime (`cgo` allocations, `mmap`
  regions, OS socket/page buffers, and binary segments) so GC reclaims memory before
  the Linux OOM killer terminates the process.
