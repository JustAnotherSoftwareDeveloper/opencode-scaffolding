# Host Agents And Cgo/eBPF Boundaries

Architect Linux node agents, Prometheus exporters, OpenTelemetry collectors, and
Go-driven eBPF control planes with strict filesystem confinement, resilient kernel
event streams, and disciplined `cgo` isolation—explicitly keeping C/Rust eBPF
kernel-program authoring outside Go's control-plane boundary.

For `go get -tool github.com/cilium/ebpf/cmd/bpf2go` codegen lockstep, load
`go-tooling-guide` and see `go-tooling-guide -> reference/codegen-sqlc-buf-and-kubebuilder.md`.
For `#cgo noescape`/`nocallback`, `runtime/cgo.Handle`, and `runtime.KeepAlive` idioms,
load `go-style-guide` and see `go-style-guide -> reference/cloud-native-and-systems-style.md`.
For `os.Root` file-operation idioms, see `go-style-guide -> reference/errors-and-resource-safety.md`.

## Host Daemon And Collector Architecture

Node agents and exporters (DaemonSets or `systemd` services) run on every host in a
fleet, so small leaks or unbounded scrapes multiply across thousands of nodes:

- **Bound scrape latency and concurrency:** Enforce per-collector timeouts shorter than
  the Prometheus/OTel scrape interval and coalesce concurrent scrapes (singleflight or
  cached snapshot) so misbehaving scrapers cannot saturate host `/proc` I/O or netlink
  sockets.
- **Cap metric label cardinality strictly:** Never place raw container IDs, full
  command lines, client IP addresses, or unbounded URLs into Prometheus metric labels
  on a host agent; bound cardinality explicitly or emit high-cardinality events as
  structured logs/traces instead.
- **Design for node reboots and transient state:** Keep host agents stateless or
  reconstructible from kernel state (`/proc`, `/sys`, netlink, pinned BPF maps) on
  startup so node crashes never require manual state repair.

## Confining `/proc`, `/sys`, And Host Filesystems With `os.Root`

Host agents frequently read mounted host directories (for example, `/host/proc` or
`/host/sys` inside a DaemonSet) using paths derived from container IDs, cgroup names,
or network interface names:

- **Open every host subtree with Go 1.24+ `os.OpenRoot`:** Pin a `*os.Root` handle at
  startup (`procRoot, err := os.OpenRoot("/host/proc")`) and read all untrusted
  relative paths exclusively through `procRoot.ReadFile(...)` / `procRoot.Open(...)`.
  `os.Root` blocks `..` traversal and symlink escapes outside the root directory using
  OS directory-handle semantics.
- **Understand what `os.Root` does not block:** `os.Root` does **not** prevent
  traversing Linux bind mounts, reading special `/proc` pseudo-files, or opening Unix
  device nodes beneath the opened directory. Combine `os.Root` with read-only volume
  mounts (`readOnly: true` in Kubernetes), strict path-segment allowlists (for example,
  numeric PIDs or validated interface names), and bounded reads (`io.LimitReader`).
- **Handle `netlink` `ENOBUFS` gracefully:** Kernel `netlink` event subscriptions
  (route, link, conntrack, or neighbor updates) drop messages with `ENOBUFS` under
  bursts. Size socket receive buffers appropriately and trigger a full state resync
  dump whenever `ENOBUFS` occurs instead of letting in-memory routing state drift
  permanently.

## Go eBPF Control-Plane Architecture (`github.com/cilium/ebpf`)

Use **`github.com/cilium/ebpf`** (`Go 1.22+`, pure-Go ELF loader with zero `libbpf`
`cgo` dependency) when a Go agent loads precompiled CO-RE eBPF bytecode, manages BPF
maps, and consumes kernel telemetry. This skill governs Go's **userspace control plane**
only; authoring, verifying, or optimizing raw C or Rust eBPF kernel programs stays
outside scope.

- **Clean lifecycle management:**
  1. Remove or configure `RLIMIT_MEMLOCK` on older kernels (`rlimit.RemoveMemlock()` on
     Linux `<5.11`; newer kernels use cgroup-based memory accounting automatically).
  2. Load generated `bpf2go` specs/objects via `load*Objects(&objs, opts)` and always
     `defer objs.Close()` so file descriptors do not leak.
  3. Attach programs exclusively through `github.com/cilium/ebpf/link` (`link.Kprobe`,
     `link.Tracepoint`, `link.AttachXDP`, `link.AttachCgroup`, `link.AttachTracing`)
     and close every `link.Link` cleanly on shutdown (or pin explicitly to `/sys/fs/bpf`
     only when graceful hitless restarts require persisting kernel attachments across
     daemon upgrades).
- **Prefer `ringbuf.Reader` over legacy `perf.Reader`:** On Linux `5.8+`, consume
  kernel-to-userspace events via `github.com/cilium/ebpf/ringbuf` for ordered,
  zero-copy-friendly memory sharing and lower CPU overhead; monitor dropped-sample
  counters explicitly and bound userspace worker queues so kernel bursts never OOM the
  Go agent.
- **Least-privilege Linux capabilities:** Request `CAP_BPF` and `CAP_PERFMON` (plus
  `CAP_NET_ADMIN` only when attaching TC/XDP/netlink networking programs) rather than
  running containers as full `privileged: true` or `CAP_SYS_ADMIN` on Linux `5.8+`.

## `cgo` Isolation And Control-Plane / Data-Plane Split

Avoid `cgo` unless a required system library, hardware SDK, or OS API has no pure-Go
equivalent:

- **Architectural costs of `cgo`:**
  - Breaks `CGO_ENABLED=0` static cross-compilation and prevents using
    `distroless/static` or `scratch` images (requiring `glibc`/`musl` matching).
  - Adds per-call scheduler transition overhead (even after Go 1.26's ~30% cgo speedup)
    and pins an OS thread for the duration of blocking C calls.
  - Hides C heap allocations (`malloc`/`free`) from Go's `GOMEMLIMIT`, `pprof` heap
    profiles, and garbage collector—increasing silent container OOM risk.
- **Isolate `cgo` behind narrow `internal/` ports:** Wrap any unavoidable C library
  behind a pure-Go interface inside `internal/<adapter>`, keep non-Linux or pure-Go
  stub/fallback implementations behind `//go:build` tags so unit tests and developer
  laptops build cleanly, and reserve explicit container memory headroom beyond
  `GOMEMLIMIT` for C allocations.
- **Split control plane from data plane when warranted:** When a system needs
  ultra-low-latency packet processing, kernel-bypass networking, or massive unmanaged
  memory structures alongside complex cluster/config orchestration, keep Go as the
  control plane (Kubernetes reconciler, xDS/config distribution, TLS/ACME, metrics) and
  communicate with a dedicated C/Rust/eBPF data-plane process over a local Unix domain
  socket, gRPC/Connect, or shared BPF maps instead of coupling them via fine-grained
  in-process `cgo` calls.
