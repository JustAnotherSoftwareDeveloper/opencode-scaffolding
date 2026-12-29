# OS Daemon Lifecycles And Reloads

Build Caddy- and Tailscale-class OS daemons that integrate cleanly with `systemd`,
Unix domain sockets, `SO_REUSEPORT`, zero-downtime `SIGHUP` reloads, bounded graceful
drain on `SIGTERM`/`SIGINT`, least-privilege OS capabilities, and Windows service
dispatchers.

For graceful-drain and Unix-socket cleanup verification harnesses, load
`go-testing-guide` and see `go-testing-guide -> reference/network-chaos-and-tls-testing.md`.

## `systemd` `sd_notify` Readiness And Watchdog

Integrate Linux daemons with `Type=notify` (or `Type=notify-reload`) so `systemd`
knows precisely when listeners are bound, reloads are complete, and the process is
healthy—without external polling scripts:

- **Minimal zero-dependency `sd_notify`:** The `sd_notify` protocol is a single
  datagram write to the Unix socket named in `NOTIFY_SOCKET` (`net.DialUnix("unixgram", ...)`),
  using `@`-prefixed abstract names where applicable. Emit:
  - `READY=1` **only after** configuration is loaded, sockets are bound, and initial
    health invariants pass.
  - `RELOADING=1` (with `MONOTONIC_USEC=<us>` on `Type=notify-reload`) when beginning a
    live reload, followed by `READY=1` once the new snapshot is active.
  - `STOPPING=1` immediately upon receiving `SIGTERM`/`SIGINT` so `systemd` marks the
    service as draining.
  - `WATCHDOG=1` on a ticker set to half `WATCHDOG_USEC` (only when `WATCHDOG_USEC` is
    present and non-empty), gating the heartbeat on an actual liveness check (such as
    control-loop progress) rather than a blind background goroutine.
- **Keep logging stdout/stderr-native:** Write structured logs to `stderr` or `stdout`
  and let `journald` collect and rotate them; avoid building in-process daemonization
  (`fork()` breaks the Go runtime) or custom log-file rotation unless required by a
  non-`systemd` target.

## Unix Domain Sockets And `systemd` Socket Activation

- **Unix domain sockets (`net.Listen("unix", path)`):**
  - Place runtime sockets in a dedicated daemon-owned directory (`RuntimeDirectory=mydaemon`
    -> `/run/mydaemon/control.sock`) with tight permissions (`0660` or `0600`) so
    client access is controlled by filesystem group/user policy or `SO_PEERCRED` peer
    credential inspection.
  - Before unlinking an existing socket path at startup, attempt a non-blocking
    `net.DialTimeout("unix", path, ...)` check (or hold a `flock` lockfile) so a second
    daemon instance never steals an active socket from a running instance.
- **`systemd` socket activation (`LISTEN_FDS` / `LISTEN_PID`):**
  - Verify `LISTEN_PID == os.Getpid()`, read `LISTEN_FDS`, and adopt file descriptors
    starting at fd `3` via `os.NewFile(uintptr(fd), name)` and `net.FileListener(f)`
    (closing the temporary `*os.File` after `FileListener` duplicates the descriptor).
  - Socket activation lets `systemd` bind privileged ports (`:80`, `:443`) and queue
    connections in the kernel listen backlog while the Go daemon runs unprivileged and
    restarts with zero dropped SYNs.

## `SO_REUSEPORT` Listener Semantics

Set `SO_REUSEPORT` via `net.ListenConfig.Control` (`syscall.SetsockoptInt` /
`golang.org/x/sys/unix.SetsockoptInt`) when running sharded per-core accept loops or
overlapping rolling restarts on Linux:

- **Know the rolling-restart caveat:** While two processes bind the same port with
  `SO_REUSEPORT`, the kernel hashes incoming packets/connections across both sockets.
  If the old process closes its listener abruptly, queued handshakes on that socket can
  reset. Prefer `systemd` socket activation or explicit fd passing over `SO_REUSEPORT`
  when strict zero-drop TCP restarts are mandatory.
- **Avoid unnecessary `SO_REUSEPORT` on standard Go HTTP servers:** Go's epoll/kqueue
  netpoller already scales a single listener across `GOMAXPROCS` worker goroutines
  cleanly; add `SO_REUSEPORT` only when profiling proves single-socket accept-queue
  contention or when coordinating multi-process UDP/QUIC workers.

## `SIGHUP` Atomic Config Reload Versus Graceful Drain (`SIGTERM`/`SIGINT`)

Separate live configuration reloads from process shutdown cleanly:

- **Graceful shutdown (`SIGTERM`, `SIGINT`):** Bind a root context with
  `ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGTERM, syscall.SIGINT)`.
  On cancellation, call `stop()` immediately so a second signal forces fast exit,
  notify `systemd` (`STOPPING=1`), and execute an ordered drain with a bounded deadline
  shorter than `TimeoutStopSec` (or Kubernetes `terminationGracePeriodSeconds`):
  1. Mark readiness probes unhealthy and stop accepting new work.
  2. Drain in-flight requests and connections (`http.Server.Shutdown`, worker queues).
  3. Flush telemetry/state stores and close sockets cleanly.
- **Atomic `SIGHUP` reload:** Handle `syscall.SIGHUP` on a dedicated `chan os.Signal`
  loop without canceling the shutdown context:
  1. Parse and fully validate the candidate configuration file and referenced certs.
  2. Build a complete immutable runtime snapshot (new routes, ACLs, TLS config).
  3. Swap the active pointer atomically (`atomic.Pointer`) so in-flight requests finish
     on the previous immutable snapshot while new requests see the new one.
  4. On any validation failure, log the error clearly and keep serving the previous
     healthy snapshot—never crash a live daemon on a syntax typo during reload.

## Privilege Dropping And Cross-Platform Service Boundaries

- **Drop privileges via the OS supervisor, not mid-process `setuid`:** Go binaries
  spawn multiple OS threads before `main()` starts. Prefer delegating user/capability
  isolation to `systemd` (`User=`, `DynamicUser=yes`, `NoNewPrivileges=true`,
  `AmbientCapabilities=CAP_NET_BIND_SERVICE`, `CapabilityBoundingSet=CAP_NET_BIND_SERVICE`,
  `ProtectSystem=strict`, `ProtectHome=true`, `PrivateTmp=true`) or container security
  contexts rather than calling raw `setuid` syscalls inside Go.
- **Cross-platform service wrappers:** Keep the core daemon lifecycle driven by a plain
  `Run(ctx context.Context) error` entry point. Wire POSIX signals and `sd_notify` in
  `//go:build unix` files and Windows Service Control Manager (`golang.org/x/sys/windows/svc`)
  in `//go:build windows` files so the service core stays portable and unit-testable.
