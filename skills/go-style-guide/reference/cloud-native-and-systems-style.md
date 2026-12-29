# Cloud-Native And Systems Style

Branch-specific code-level craft for Kubernetes operators, network daemons, reverse
proxies, host agents, and allocation-sensitive systems code. For cluster topology, CRD
design, TLS/ACME, and GC/runtime architecture, load
`go-cloud-native-architecture-guide` and see
`go-cloud-native-architecture-guide -> reference/kubernetes-operators-and-reconcilers.md`.

## `net/netip` Value Types Over `net.IP`

Use `net/netip` (`netip.Addr`, `netip.AddrPort`, `netip.Prefix`) instead of `net.IP`
and `*net.TCPAddr` across packet parsers, routing tables, allowlists, and policy maps:

- `netip.Addr` is an immutable, comparable value type that allocates zero heap memory
  and works directly as a Go map key (`map[netip.Addr]PeerState`) without string
  conversion.
- Reject mutable `net.IP` byte slices (which can silently alias or mutate across
  goroutines and conflate 4-byte vs. 16-byte IPv4-mapped forms); convert at legacy
  `net` API boundaries with `netip.AddrFromSlice` or `addr.AsSlice()`.

```go
func allowPeer(raw string, allowed map[netip.Addr]struct{}) (bool, error) {
	addr, err := netip.ParseAddr(raw)
	if err != nil {
		return false, fmt.Errorf("parse peer addr %q: %w", raw, err)
	}
	_, ok := allowed[addr.Unmap()]
	return ok, nil
}
```

## Hot-Path Allocation Discipline And `sync.Pool` Guards

Measure with benchmarks and escape analysis before adding manual pooling. When
profiling justifies `sync.Pool`, enforce four safety guards:

- **Pool pointers, not value structs:** Store `*bytes.Buffer` or `*Frame`, never
  `bytes.Buffer` by value — passing a non-pointer struct to `pool.Put(v)` boxes it into
  an `any` interface and allocates on every `Put`.
- **Reset state and cap capacity before `Put`:** Zero sensitive fields, reset length,
  and discard oversized buffers so a single multi-megabyte spike never pins huge memory
  in the pool permanently:

```go
const maxPooledCap = 64 * 1024

var bufPool = sync.Pool{
	New: func() any { return new(bytes.Buffer) },
}

func putBuffer(b *bytes.Buffer) {
	if b == nil || b.Cap() > maxPooledCap {
		return
	}
	b.Reset()
	bufPool.Put(b)
}
```

- **Prevent use-after-put aliasing:** Never return a slice backed by a pooled buffer to
  callers after returning the buffer to the pool; copy out (`slices.Clone`) any bytes
  that outlive the handler.
- **Treat pools as ephemeral caches:** GC may evict `sync.Pool` entries at any cycle.
  Never store connection pools, file handles, or state requiring deterministic cleanup
  inside `sync.Pool`.

## `cgo` Boundary Idioms (`#cgo noescape` And `#cgo nocallback`)

- **Confine `import "C"` to narrow `internal/` adapters:** Never expose `C.*` types in
  exported Go signatures, and keep pure-Go build-tag implementations where feasible so
  `CGO_ENABLED=0` targets remain clean.
- **Follow cgo pointer rules strictly:** Never pass a Go pointer that points to memory
  containing another Go pointer into C. Pass opaque integer handles across C callbacks
  via `runtime/cgo.Handle`, and call `runtime.KeepAlive(obj)` after C calls that
  reference memory derived from a Go object.
- **Use `#cgo noescape` and `#cgo nocallback` only when proven true:** On verified hot
  C leaf functions (for example, hashing, compression, or kernel syscall wrappers) that
  neither retain the passed Go pointer nor call back into Go, annotate the C symbol so
  the compiler avoids forced heap escapes and reduces call overhead:

```go
/*
#cgo noescape fast_crc32
#cgo nocallback fast_crc32
#include <stdint.h>
uint32_t fast_crc32(const uint8_t *buf, size_t len);
*/
import "C"
```

- **Amortize transitions:** Batch buffers or records across a single cgo call instead
  of crossing the Go-to-C boundary inside a per-element loop.

## Kubernetes `Reconcile` Code-Level Idioms

Write `controller-runtime` reconcilers as deterministic, level-based state machines:

- **Idempotency and `IgnoreNotFound`:** Observe actual vs. desired state on every
  reconcile rather than assuming edge events were never dropped. Treat a missing
  primary object as clean deletion via `client.IgnoreNotFound(err)`.
- **Never mutate raw informer lister pointers; snapshot before patching:** When reading
  directly from raw `client-go` informer listers (or `controller-runtime` caches
  configured with unsafe zero-copy reads), call `obj.DeepCopy()` before mutating so you
  never corrupt shared in-memory cache state. In standard `controller-runtime`
  reconcilers where `r.Get` already populates a fresh copy, still take a
  `before := obj.DeepCopy()` snapshot before mutating so `client.MergeFrom(before)`
  computes a minimal patch diff.
- **Patch `.Status` separately and prefer `MergeFrom`:** Update status exclusively via
  `r.Status().Patch(ctx, obj, client.MergeFrom(before))` (never via `r.Update`), and
  return optimistic concurrency conflicts (`409 Conflict`) to let `controller-runtime`
  requeue cleanly instead of sleeping or retrying in tight loops inside `Reconcile`.
- **Use context-scoped structured logging:** Retrieve the logger via
  `log := logf.FromContext(ctx)` (never global `slog`/`fmt.Println`), attach stable
  key-value pairs, log errors once at the reconcile boundary, and put high-frequency
  no-op trace messages at `log.V(1).Info(...)` so healthy clusters stay quiet.

```go
func (r *WidgetReconciler) Reconcile(ctx context.Context, req ctrl.Request) (ctrl.Result, error) {
	log := logf.FromContext(ctx)

	var widget v1alpha1.Widget
	if err := r.Get(ctx, req.NamespacedName, &widget); err != nil {
		return ctrl.Result{}, client.IgnoreNotFound(err)
	}

	before := widget.DeepCopy()
	if err := r.syncStatus(ctx, &widget); err != nil {
		return ctrl.Result{}, fmt.Errorf("sync widget status: %w", err)
	}
	if !equality.Semantic.DeepEqual(before.Status, widget.Status) {
		if err := r.Status().Patch(ctx, &widget, client.MergeFrom(before)); err != nil {
			return ctrl.Result{}, fmt.Errorf("patch widget status: %w", err)
		}
		log.Info("updated widget status", "phase", widget.Status.Phase)
	}
	return ctrl.Result{}, nil
}
```
