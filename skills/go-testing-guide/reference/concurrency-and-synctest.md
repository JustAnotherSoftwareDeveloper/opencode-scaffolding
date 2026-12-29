# Concurrency And Synctest

Eliminate data races and flaky `time.Sleep` timing assumptions by combining mandatory
`-race` runs with Go 1.25+/1.27+ `testing/synctest` isolated bubbles.

## Mandatory Race Detector Discipline

Run `go test -race ./...` as a non-negotiable local and CI gate for every Go package:

- **Know the runtime requirements:** The race detector requires `CGO_ENABLED=1` and a C
  toolchain on the test runner (even when production binaries compile with
  `CGO_ENABLED=0`). Keep build and test environments separated cleanly.
- **Defeat Go's test cache and order masking:** In CI or when investigating flaky
  concurrency, run `go test -race -count=1 -shuffle=on ./...`. Repeated `-count=5` runs
  locally quickly expose low-probability scheduling races.
- **Scope race-sensitive tests carefully:** The race detector increases memory and CPU
  overhead (~2x–10x). Cap goroutine counts in unit tests (tens, not tens of thousands)
  and avoid running `testing.AllocsPerRun` or tight latency assertions under `-race`.

## Isolated Bubbles With `testing/synctest` (Go 1.25+)

`testing/synctest` executes concurrent code inside an isolated **bubble** with a
deterministic fake clock starting at `2000-01-01T00:00:00Z`. Bubble time advances
instantly—and **only**—when every goroutine in the bubble is **durably blocked**.

- **`synctest.Test(t, func(t *testing.T) { ... })`:** Launches the bubble, runs the test
  closure as the root goroutine, and waits for all goroutines started inside the bubble
  to exit before returning. If a background goroutine leaks or deadlocks, `synctest.Test`
  fails the test immediately instead of hanging until the test binary times out.
- **`synctest.Wait()`:** Blocks until every other goroutine in the bubble is durably
  blocked. Use it to assert intermediate state after spawning background work without
  sleeping or adding test-only synchronization hooks to production code.
- **`synctest.Sleep(d)` (Go 1.27+):** Equivalent to `time.Sleep(d); synctest.Wait()`.
  Prefer `synctest.Sleep(d)` over bare `time.Sleep(d)` inside tests: when both the test
  and the system under test wake at the exact same fake timestamp, `synctest.Sleep(d)`
  waits until the system under test settles before assertions execute.

```go
func TestRetryAfterBackoff(t *testing.T) {
	t.Parallel()

	synctest.Test(t, func(t *testing.T) {
		var attempts atomic.Int32
		srv := httptest.NewTestServer(t, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if attempts.Add(1) < 3 {
				w.WriteHeader(http.StatusServiceUnavailable)
				return
			}
			w.WriteHeader(http.StatusOK)
		}))

		ctx, cancel := context.WithTimeout(t.Context(), 10*time.Second)
		defer cancel()

		errCh := make(chan error, 1)
		go func() {
			errCh <- FetchWithBackoff(ctx, srv.Client(), "http://example.com/data", time.Second)
		}()

		synctest.Sleep(time.Second)
		if got := attempts.Load(); got != 2 {
			t.Fatalf("attempts after 1s = %d, want 2", got)
		}

		synctest.Sleep(2 * time.Second)
		if err := <-errCh; err != nil {
			t.Fatalf("FetchWithBackoff returned %v, want nil", err)
		}
	})
}
```

## Durable Blocking Rules And Bubble Isolation Gotchas

Misunderstanding what counts as **durably blocked** causes confusing deadlocks or
non-advancing fake clocks inside `testing/synctest`:

- **Durably blocking operations (advance fake clock / satisfy `synctest.Wait`):**
  - Blocking send or receive on a channel created inside the bubble.
  - Blocking `select` where every case uses a channel created inside the bubble.
  - `sync.Cond.Wait`.
  - `sync.WaitGroup.Wait` when `Add` or `Go` was called inside the bubble.
  - `time.Sleep` and channel receives on bubbled `time.Timer` / `time.Ticker`.
- **Non-durably blocking operations (prevent bubble time from advancing):**
  - Locking a `sync.Mutex` or `sync.RWMutex`.
  - Blocking on real OS I/O (loopback TCP sockets, files, pipes to subprocesses).
  - External syscalls or waiting on goroutines created outside the bubble.
- **Cross-bubble panics:** Channels, `time.Timer`, and `time.Ticker` created inside a
  bubble belong strictly to that bubble; touching them from outside panics. Never share
  package-level channels or timers with a `synctest.Test` bubble.
- **Package-level `WaitGroup` caveat:** A package-variable value `var wg sync.WaitGroup`
  cannot bind to a bubble and may not durably block. Pass a local `sync.WaitGroup` (or
  pointer `new(sync.WaitGroup)`) inside the bubble.
- **Cleanup/finalizer boundary:** `runtime.AddCleanup` and `runtime.SetFinalizer`
  callbacks execute outside any bubble.

## In-Memory HTTP And Protocol Networking In Bubbles

- **`httptest.NewTestServer(t, handler)` (Go 1.27+):** Uses an in-memory network by
  default—making it directly compatible with `testing/synctest` without OS socket I/O or
  ephemeral port exhaustion.
  - Do **not** call `srv.Start()` or `srv.StartTLS()` when staying on the in-memory
    network; `srv.Client()` routes both `http://` and `https://` requests (for any
    hostname) to `handler` in memory.
  - `httptest.NewTestServer` automatically registers `t.Cleanup` to close the server and
    fails the test if `handler` panics with anything other than `http.ErrAbortHandler`.
- **`net.Pipe()` for raw TCP/stream code:** Because `net.Pipe()` communicates purely
  over in-memory channels created inside the bubble, protocol readers and writers block
  durably and work cleanly with `synctest.Wait()` and `synctest.Sleep()`.
- **Brownfield Go 1.24 fallback:** When a repository's `go.mod` floor predates Go 1.25,
  inject a fake clock interface or channel-based barrier into constructors rather than
  falling back to wall-clock `time.Sleep` assertions.
