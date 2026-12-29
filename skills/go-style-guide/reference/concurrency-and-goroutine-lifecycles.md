# Concurrency And Goroutine Lifecycles

Make every goroutine's lifetime, cancellation trigger, and synchronization contract
obvious from the code that starts it.

## Explicit Goroutine Ownership

- **Leave concurrency to the caller:** Write synchronous APIs by default. Callers can
  add concurrency cleanly around a synchronous function, whereas stripping hidden
  background goroutines out of a library is difficult.
- **No fire-and-forget goroutines:** Before writing `go fn()`, confirm how the
  goroutine stops when the caller cancels or the process shuts down, how the owner
  waits for it to exit, and where its error goes. If you cannot answer all three, do
  not spawn the goroutine.

## `context.Context` Discipline

- Pass `ctx context.Context` as the first parameter of every function performing I/O,
  RPC, database access, or cancellable work. Never store a `context.Context` as a
  struct field (the stdlib `*http.Request` is a narrow historical exception).
- Propagate the caller's `ctx` end to end; never substitute `context.Background()`
  inside internal helpers or libraries. When a handler must complete a short cleanup or
  audit write after client cancellation, derive a bounded context explicitly:

```go
cleanupCtx, cancel := context.WithTimeout(context.WithoutCancel(ctx), 2*time.Second)
defer cancel()
```

- Call `defer cancel()` immediately after `context.WithCancel`, `WithTimeout`, or
  `WithDeadline`. Prefer `context.WithCancelCause` / `WithTimeoutCause` when downstream
  diagnostics benefit from knowing why cancellation fired.

## Structured Coordination (`errgroup` And `WaitGroup`)

- Use `golang.org/x/sync/errgroup` (`errgroup.WithContext(ctx)`) for parallel work that
  returns errors and should cancel siblings on first failure. Bound fan-out with
  `g.SetLimit(maxConcurrency)` so spikes cannot exhaust memory or file descriptors:

```go
g, gctx := errgroup.WithContext(ctx)
g.SetLimit(8)

for _, item := range items {
	g.Go(func() error {
		return processItem(gctx, item)
	})
}
if err := g.Wait(); err != nil {
	return fmt.Errorf("process batch: %w", err)
}
```

- For fire-and-join work without error returns, use Go 1.25+ `wg.Go(func() { ... })`
  (which eliminates `wg.Add(1)` / `defer wg.Done()` placement bugs). On Go 1.24, always
  call `wg.Add(1)` in the spawning goroutine *before* `go func()`.

## Channel Sizing And Ownership

- Size channels to **`0`** (unbuffered synchronous handoff) or **`1`** (single buffered
  signal or non-blocking result). Any larger buffer size requires a clear, documented
  backpressure rationale — arbitrary buffers like `make(chan T, 100)` hide stalls until
  they deadlock under load.
- Only the **sender** closes a channel, never the receiver. When multiple producers
  share a channel, close it only after a `sync.WaitGroup` confirms all producers have
  exited.
- Guard channel sends and receives inside `select` with `<-ctx.Done()` so goroutines
  cannot block forever after cancellation.

## Zero-Value Mutexes And Typed `sync/atomic`

- Declare mutexes as unexported zero-value struct fields (`mu sync.Mutex` or
  `mu sync.RWMutex`), never as `*sync.Mutex` and never embedded in an exported struct.
  Place guarded fields directly below `mu` with a short comment:

```go
type TokenCache struct {
	mu     sync.RWMutex // guards tokens
	tokens map[string]Token
}
```

- Keep critical sections short and pure: copy or swap state under the lock, release the
  lock, then perform I/O or invoke caller callbacks. Never hold a mutex across network
  calls or recursive re-entry.
- Prefer Go stdlib typed atomics (`atomic.Bool`, `atomic.Int64`, `atomic.Uint64`,
  `atomic.Pointer`) for simple counters, readiness flags, and immutable config pointer
  swaps instead of raw `atomic.Load*`/`Store*` calls or legacy `go.uber.org/atomic`
  wrappers.

## Timers And Tickers

- Always `defer ticker.Stop()` when creating a `time.NewTicker`.
- Go 1.23+ guarantees that unreferenced timers and tickers are garbage-collected and
  that `Reset`/`Stop` leave no stale values in `t.C`, eliminating the legacy manual
  drain dance. In hot loops that sleep with cancellation, still prefer creating one
  `time.NewTimer` and calling `Reset` over calling `time.After` per iteration.
