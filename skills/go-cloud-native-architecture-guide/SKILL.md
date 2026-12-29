---
name: go-cloud-native-architecture-guide
description: "Use as passive guidance for Cloud-Native and Systems Go architecture: Kubebuilder v4 and controller-runtime Kubernetes operators, CRD versioning/CEL/webhooks, reverse proxies and network daemons, TLS/mTLS/ACME/SPIFFE, OS daemon lifecycles and reloads, Go 1.25–1.27 container runtime and GC tuning, pprof/FlightRecorder/goroutineleak profiling, host agents and cgo/eBPF control-plane boundaries, and cloud-native deployment topology."
selection:
  role: reference
  tags:
    actions: [architect Kubernetes operator, design CRD and webhook, architect network daemon, configure TLS and mTLS, design OS daemon lifecycle, tune Go container runtime and GC, profile Go production service, architect host agent, design cloud-native deployment]
    inputs: [Kubernetes operator design, CRD schema requirements, reverse proxy or network daemon requirements, TLS or mTLS architecture, daemon lifecycle requirements, Go GC or latency profile, host agent or eBPF control-plane requirements]
    outputs: [Cloud-Native Go architecture guidance]
    topics: [Kubebuilder v4, controller-runtime, client-go, CRDs, CEL validation, admission webhooks, ReverseProxy, net/netip, http.Protocols, TLS, mTLS, ACME, SPIFFE, systemd sd_notify, SO_REUSEPORT, GOMAXPROCS, GOMEMLIMIT, Green Tea GC, pprof, FlightRecorder, goroutineleak, cilium/ebpf, cgo, PodSecurity restricted]
    environments: [Kubernetes operator, Go network daemon, reverse proxy, host agent, containerized Go infrastructure]
    constraints: [passive reference, Cloud-Native Go scope, preserve existing repo architecture unless migrating]
  use_when:
    - "designing Kubernetes operators, reconcilers, CRDs, CEL rules, or admission/conversion webhooks in Go"
    - "architecting Go network daemons, proxies, TLS/mTLS/ACME/SPIFFE, OS daemons, host agents, or cgo/eBPF control planes"
    - "tuning Go 1.25–1.27 container GOMAXPROCS, GOMEMLIMIT, Green Tea GC, pprof, FlightRecorder, or goroutineleak"
  not_for:
    - "business CRUD web APIs, SQL services, standalone non-infra libraries, or dev CLIs (use go-enterprise-architecture-guide)"
    - "code-level Go idioms, net/netip style, sync.Pool guards, cgo annotations, or Reconcile code style (use go-style-guide)"
    - "Dockerfile, ko, GoReleaser, SLSA, controller-gen, bpf2go, or Kustomize/Helm/OLM build commands (use go-tooling-guide)"
    - "envtest, kind, network chaos/TLS tests, goleak, or FlightRecorder test harnesses (use go-testing-guide)"
    - "raw C/Rust eBPF kernel programs beyond Go's cgo/eBPF boundary, TinyGo firmware, or Go browser/Wasm frontends"
    - "OpenCode repository scripts under scripts/ (use skill-script-python-writer or skill-script-node-writer)"
  supports: [cloud-native-go-writer]
class: documentation
---

# Cloud-Native Go Architecture Guide

Passive architectural reference for designing **Cloud-Native and Systems Go**
infrastructure: Kubernetes operators and controllers, high-concurrency network daemons
and reverse proxies, mTLS/ACME/SPIFFE services, Caddy/Tailscale-class OS daemons, host
and node agents, and Go 1.25–1.27 container runtime, GC, and allocation tuning.

## Defaults, Precedence, And Cross-Skill Boundaries

Preserve an existing repository's Go version floor, controller framework, TLS manager,
and deployment topology unless migration is explicitly requested. For greenfield work,
default to **Go 1.27+** (with Go 1.24–1.26 parity), **Kubebuilder v4** +
**`sigs.k8s.io/controller-runtime`** in 1:1 minor-version lockstep with `k8s.io/client-go`,
CEL CRD validation ahead of webhooks, stdlib `net/http` (`http.Protocols`,
`httputil.ReverseProxy`, `net/netip`, `crypto/tls`), native Go 1.25+ cgroup-aware
`GOMAXPROCS`, `GOMEMLIMIT`, and PodSecurity `restricted` distroless/scratch deployments.

Load sibling passive Go guides explicitly when crossing architectural boundaries:

- **Code-level style and idioms:** Load `go-style-guide` and consult
  `go-style-guide -> reference/cloud-native-and-systems-style.md` for `net/netip`,
  `sync.Pool`, `#cgo noescape`/`nocallback`, and `Reconcile` code patterns.
- **Build, codegen, and packaging commands:** Load `go-tooling-guide` and consult
  `go-tooling-guide -> reference/containers-distroless-and-ko.md`,
  `go-tooling-guide -> reference/cross-compilation-goreleaser-and-supply-chain.md`,
  `go-tooling-guide -> reference/codegen-sqlc-buf-and-kubebuilder.md`, and
  `go-tooling-guide -> reference/k8s-manifests-and-operator-packaging.md`.
- **Verification and test harnesses:** Load `go-testing-guide` and consult
  `go-testing-guide -> reference/cloud-native-envtest-and-kind.md`,
  `go-testing-guide -> reference/network-chaos-and-tls-testing.md`, and
  `go-testing-guide -> reference/runtime-profiling-and-leak-testing.md`.

## Reference Files

- [Kubernetes Operators And Reconcilers](reference/kubernetes-operators-and-reconcilers.md) —
  Kubebuilder v4 and `controller-runtime`/`client-go` lockstep, level-based idempotency,
  status subresources, finalizers, `OwnerReference` vs. cross-namespace watches,
  informer cache vs. live `APIReader`, leader election, requeue rates, and predicates.
- [CRDs, Versioning, And Webhooks](reference/crds-versioning-and-webhooks.md) —
  CRD lifecycle (`v1alpha1` → `v1beta1` → `v1`), CEL validation preferred over webhooks,
  hub-and-spoke conversion webhooks, admission `failurePolicy`, cert rotation, and
  least-privilege RBAC design.
- [Network Daemons And Proxies](reference/network-daemons-and-proxies.md) —
  `httputil.ReverseProxy` (`Rewrite`, hop-by-hop headers, transport pool tuning),
  `net/netip` routing/ACLs, `http.Protocols` (HTTP/1.1, H2, h2c), connection draining,
  and backpressure/bounded concurrency.
- [TLS, mTLS, And ACME](reference/tls-mtls-and-acme.md) —
  Hardened TLS 1.3 posture, `GetCertificate`/`GetConfigForClient` hot rotation, mTLS
  `VerifyPeerCertificate`, ACME (`autocert`/Caddy/`certmagic`/`cert-manager`), and
  SPIFFE/SPIRE workload identity.
- [OS Daemon Lifecycles And Reloads](reference/os-daemon-lifecycles-and-reloads.md) —
  `systemd` `sd_notify` and socket activation, Unix domain sockets, `SO_REUSEPORT`,
  `SIGHUP` atomic config reload vs. `SIGTERM`/`SIGINT` graceful drain, privilege
  dropping, and Windows service boundaries.
- [Container Runtime And GC Tuning](reference/container-runtime-and-gc-tuning.md) —
  Go 1.25+ cgroup-aware `GOMAXPROCS` (retiring `automaxprocs`), `GOMEMLIMIT` + `GOGC`,
  Go 1.26+ Green Tea GC, Go 1.27+ `<80B` allocator, and avoiding tracing-GC
  pointer-graph cliffs.
- [Profiling, Tracing, And Zero-Alloc](reference/profiling-tracing-and-zero-alloc.md) —
  Loopback-only `net/http/pprof`, continuous profiling, `runtime/trace.FlightRecorder`,
  Go 1.26+/1.27+ `goroutineleak` profiling, escape analysis, and allocation budgets.
- [Host Agents And Cgo/eBPF Boundaries](reference/host-agents-and-cgo-ebpf-boundaries.md) —
  Node/host agent design, `netlink`/procfs/sysfs confinement with `os.Root`,
  `github.com/cilium/ebpf` Go control-plane loaders/maps/ringbuf, and `cgo` isolation.
- [Cloud-Native Packaging And Ko](reference/cloud-native-packaging-and-ko.md) —
  Operator/DaemonSet/proxy deployment topology, immutable image digests, PodSecurity
  `restricted`, distroless/scratch runtime constraints, multi-arch rollouts, and
  cluster admission SBOM/attestation verification.
