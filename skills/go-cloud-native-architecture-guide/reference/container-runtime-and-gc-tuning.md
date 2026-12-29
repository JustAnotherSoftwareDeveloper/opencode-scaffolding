# Container Runtime And GC Tuning

Configure Go 1.25–1.27 cloud-native services for dense container fleets by aligning
cgroup-aware `GOMAXPROCS`, `GOMEMLIMIT`, `GOGC`, Green Tea GC, Go 1.27+ small-object
allocation, and pointer-free data layouts with container resource limits.

For automated `GOMEMLIMIT` memory-ceiling stress tests and GC CPU fraction assertions,
load `go-testing-guide` and see `go-testing-guide -> reference/runtime-profiling-and-leak-testing.md`.

## Go 1.25+ Cgroup-Aware `GOMAXPROCS`

Starting with **Go 1.25**, the Go runtime reads Linux cgroup CPU quotas natively
(cgroup v2 `cpu.max` and cgroup v1 `cpu.cfs_quota_us` / `cpu.cfs_period_us`) and
periodically updates `GOMAXPROCS` (up to once per second, or less when idle):

- **Remove `go.uber.org/automaxprocs` on Go 1.25+:** Setting the `GOMAXPROCS`
  environment variable or calling `runtime.GOMAXPROCS(n)` (which `automaxprocs` does at
  init time) **disables** the runtime's automatic dynamic updates. Drop `automaxprocs`
  when upgrading `go.mod` to `go 1.25` or higher so in-place pod vertical scaling
  (Kubernetes in-place resource resize) takes effect automatically. Keep `automaxprocs`
  only for brownfield modules pinned to `go 1.24` or lower.
- **CPU limit vs. CPU request semantics:** Cgroup CPU quota maps to the container's
  Kubernetes **CPU limit**, not its CPU request. If a pod sets a CPU request without a
  CPU limit, Go defaults to the host's logical CPU count (or CPU affinity mask)—which
  can over-provision scheduler threads on noisy multi-tenant nodes unless constrained by
  cpuset pinning or an explicit `GOMAXPROCS` override.
- **Rounding and floor behavior:** Go computes the minimum of logical CPUs, CPU
  affinity mask count, and cgroup CPU quota/period, rounds fractional quotas **up**
  (e.g., `1500m` -> `2`), and never lowers the default below **2** unless logical or
  affinity CPUs are below 2.
- **Escape hatches:** Call `runtime.SetDefaultGOMAXPROCS()` to restore automatic
  updating (or trigger an immediate recalculation), or opt out via
  `GODEBUG=containermaxprocs=0` / `GODEBUG=updatemaxprocs=0` (note: both default to `0`
  when `go.mod` targets `go 1.24` or lower).

## `GOMEMLIMIT` And `GOGC` Sizing

`GOMEMLIMIT` sets a soft memory limit covering Go's heap and runtime-managed memory
(stacks, goroutines, GC metadata), while **excluding** binary text/data mappings,
kernel page cache, and `cgo`/off-heap memory:

- **Default container ratio (80%–90% of cgroup limit):** Set `GOMEMLIMIT` to roughly
  **80%–90%** of the container's memory limit (using IEC suffixes such as `900MiB` for
  a `1Gi` container, or `75%` when the process also holds `cgo` allocations or large
  mmap buffers). Inject it declaratively in Kubernetes via the Downward API or a
  container startup wrapper rather than hardcoding static numbers in code.
- **Pair `GOMEMLIMIT` with default `GOGC=100` first:** Keep `GOGC=100` so steady-state
  workloads maintain comfortable headroom and low GC CPU, while `GOMEMLIMIT` acts as a
  safety ceiling that accelerates GC during traffic spikes before the Linux OOM killer
  fires.
- **Use `GOGC=off` + `GOMEMLIMIT` cautiously:** Disabling `GOGC` maximizes throughput
  for batch workers or bursty services that want to use the full container memory
  envelope, but increases sensitivity to live-set growth—if live memory approaches
  `GOMEMLIMIT`, Go caps GC CPU overhead at ~50% (soft limit) to prevent total
  livelock, which means an unbounded live set will still OOM. Monitor
  `/gc/cycles/total:gc-cycles` and `/cpu/classes/gc/total:cpu-seconds` via
  `runtime/metrics` to alert on GC thrashing before OOMs occur.

## Go 1.26+ Green Tea GC And Go 1.27+ Small-Object Allocator

Modern Go runtimes significantly reduce GC and allocation overhead without code changes,
but knowing how they behave prevents premature workarounds:

- **Go 1.26+ Green Tea GC (default):** Replaces traditional object-by-object graph
  marking with a locality-aware, span-based scanning algorithm that typically reduces
  GC CPU overhead by **10%–40%** across allocation-heavy services, plus an additional
  **~10%** reduction on modern amd64 CPUs supporting AVX-512/vector scanning (Ice Lake,
  Zen 4+). No flag is required on Go 1.26+ (`GOEXPERIMENT=nogreenteagc` exists only as
  a temporary diagnostic comparison knob where supported).
- **Go 1.27+ specialized `<80B` small-object allocator:** Reduces allocation cost for
  tiny heap objects (`<80` bytes) by up to **30%**, making idiomatic small structs and
  short-lived wrappers meaningfully cheaper on hot paths. Still eliminate unnecessary
  heap escapes first rather than relying on faster allocation to mask inner-loop churn.

## Avoiding Tracing-GC Pointer-Graph Cliffs

Even with `GOMEMLIMIT` and Green Tea GC, Go's garbage collector is a **tracing GC**:
mark-phase work scales with the number of **reachable heap pointers**, not just the
allocation rate. Services holding tens of millions of long-lived, pointer-rich cached
objects (for example, large in-memory LRU maps of structs containing `string`, slices,
or child pointers) incur periodic full-heap mark scans (including Go's 2-minute forced
GC cycle) that cause tail-latency spikes.

Prevent pointer-graph cliffs in large in-memory caches and network state tables:

- **Make large caches pointer-free (`noscan`):** Store fixed-size value types or packed
  byte blobs (`[]byte` slabs or ring buffers) addressed by `uint32`/`uint64` offsets or
  indices instead of Go pointers. Go marks pointer-free allocations (`noscan`) in O(1)
  time without scanning their contents.
- **Avoid `map[string]*Entry` at multi-million scale:** A `map[uint64]uint64` or
  `map[uint64][32]byte` holds zero pointers inside its buckets (`noscan`), whereas
  `string` keys and `*Entry` values force the GC to trace every live key and struct.
- **Pack strings into arena slabs:** For giant read-mostly symbol/route/metadata tables,
  concatenate bytes into one `[]byte` (or single backing `string`) and store
  `(offset uint32, length uint32)` value pairs so millions of logical entries collapse
  into a handful of GC-visible pointers.
- **Know the runtime boundary:** If a workload strictly requires tens of gigabytes of
  mutable, pointer-dense object graphs under single-digit-millisecond p99.9 SLOs and
  cannot adopt flat pointer-free slabs, evaluate an out-of-process cache or a non-GC
  data-plane component rather than fighting the tracing collector indefinitely.
