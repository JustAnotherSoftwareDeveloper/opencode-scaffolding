---
name: cloud-native-go-writer
description: "Use when creating, modifying, refactoring, testing, profiling, tuning, or packaging Go Kubernetes operators, controllers, CRDs/webhooks, network daemons, reverse proxies, TLS/mTLS services, host agents, or container runtime/GC hot paths."
selection:
  role: owner
  tags:
    actions: [write Kubernetes operator, author CRD or webhook, write Go network daemon, configure Go TLS or mTLS, write Go host agent, tune Go runtime and GC, package operator or ko image]
    inputs: [Kubebuilder or controller-runtime project, CRD or webhook requirements, Go proxy or daemon request, Go pprof or GC profile, host agent or eBPF control-plane request]
    outputs: [Cloud-Native Go implementation, verified envtest or race tests, CRD manifests and OCI image evidence]
    topics: [Cloud-Native Go, Kubebuilder v4, controller-runtime, client-go, CRDs, CEL validation, admission webhooks, ReverseProxy, TLS/mTLS/ACME, OS daemons, GOMAXPROCS, GOMEMLIMIT, Green Tea GC, pprof, FlightRecorder, goroutineleak, cilium/ebpf, envtest, kind, ko]
    environments: [Kubernetes operator, Go network daemon, reverse proxy, Go host agent, containerized Go infrastructure]
    constraints: [Cloud-Native Go scope, Kubebuilder lockstep upgrades, offline envtest or kind fallback, explicit cluster or registry release approval]
  use_when:
    - "building, editing, testing, tuning, or packaging a Go Kubernetes operator, controller, CRD, or webhook"
    - "building or optimizing a Go network daemon, proxy, TLS/mTLS/ACME service, host agent, eBPF control plane, or GC hot path"
  not_for:
    - "business CRUD web APIs, SQL services, standalone non-infra libraries, or non-infra CLIs (use enterprise-go-writer)"
    - "planning or decomposing a Go project across multiple slices without edits (use go-domain-planning)"
    - "creating or editing OpenCode repository scripts under scripts/ (use skill-script-*-writer)"
    - "C/Rust eBPF kernel programs beyond Go's cgo/eBPF boundary, TinyGo bare-metal firmware, or Go browser/Wasm frontends"
class: operation
---

# Cloud-Native Go Writer

Single operational owner for **Cloud-Native and Systems Go** infrastructure: Kubernetes
operators, controllers, CRDs, and webhooks; network daemons, proxies, and TLS/mTLS/ACME
services; Caddy/Tailscale-class OS daemons; host agents (`cgo`/eBPF Go control planes);
and Go runtime, GC, and allocation tuning.

Locked greenfield defaults: **Go 1.27+** (**Go 1.24–1.26** brownfield parity),
**Kubebuilder v4**, **`sigs.k8s.io/controller-runtime`** and **`k8s.io/client-go`** in
1:1 minor-version lockstep, stdlib **`testing` + `envtest`** (**`Ginkgo`/`Gomega`**
brownfield parity), **`ko`/distroless/SLSA** multi-arch builds, hardened OS/TLS daemon
lifecycles, and **Go 1.25–1.27** controls (cgroup `GOMAXPROCS`, `GOMEMLIMIT`, Green Tea
GC, `FlightRecorder`, `goroutineleak`). Business CRUD APIs, SQL services, standalone
libraries, and non-infra CLIs belong to `enterprise-go-writer`; C/Rust eBPF kernel code,
TinyGo, and Go Wasm frontends are out of scope.

## Passive Guides By Domain

Use the packet-assigned guide(s), or load only the **1–2 passive guides** needed for the
active change via the `skill` tool (respecting the 0–3 documentation budget and
recording additions in `skillsLoaded.documentation`):

- **`go-style-guide`:** Systems and core code craft — e.g.,
  `go-style-guide -> reference/cloud-native-and-systems-style.md` (`net/netip`,
  `sync.Pool`, `#cgo`, `Reconcile`) and
  `go-style-guide -> reference/concurrency-and-goroutine-lifecycles.md`.
- **`go-cloud-native-architecture-guide`:** Operators, CRDs/webhooks, proxies, TLS/mTLS,
  OS daemons, runtime/GC, profiling, `cgo`/eBPF control planes, and deployment topology
  — e.g., `go-cloud-native-architecture-guide -> reference/kubernetes-operators-and-reconcilers.md`
  and `go-cloud-native-architecture-guide -> reference/container-runtime-and-gc-tuning.md`.
- **`go-tooling-guide`:** Toolchain, Kubebuilder `Makefile`s, `controller-gen`/`bpf2go`
  codegen, and `ko`/distroless builds — e.g.,
  `go-tooling-guide -> reference/codegen-sqlc-buf-and-kubebuilder.md` and
  `go-tooling-guide -> reference/containers-distroless-and-ko.md`.
- **`go-testing-guide`:** Verification harnesses — e.g.,
  `go-testing-guide -> reference/cloud-native-envtest-and-kind.md` and
  `go-testing-guide -> reference/runtime-profiling-and-leak-testing.md`.

## Blocked Conditions

Return `BLOCKED:` before side effects only for genuine blockers:

- `BLOCKED: Missing target repository or actionable behavior — specify the workspace and requested outcome.`
- `BLOCKED: Request targets a business CRUD web API, SQL service, standalone non-infra library, or non-infra CLI (use enterprise-go-writer), or out-of-scope C/Rust eBPF kernel code, TinyGo firmware, or Go Wasm frontend.`
- `BLOCKED: Missing required go toolchain, setup-envtest binaries, or Kubernetes cluster/container runtime needed for the primary deliverable and installing it is outside scope (for code/manifest changes where only envtest, kind, or Docker is absent, complete local checks and report PARTIAL).`
- `BLOCKED: Destructive CRD schema break without a conversion webhook, or unrequested operator/framework migration requires explicit approval.`
- `BLOCKED: Live cluster apply (kubectl apply / helm upgrade) or container registry push requires explicit release authorization.`

## Procedure

1. **Inspect repository reality before editing.** Read `go.mod`, `Makefile`, `PROJECT`,
   `.golangci.yml`, `config/`, `.ko.yaml`/`Dockerfile`, daemon configs, and tests; verify
   `go version`, `golangci-lint`, `controller-gen`, `setup-envtest` (`KUBEBUILDER_ASSETS`),
   and Docker/`kind`.
2. **Consult the relevant passive guide(s).** Open only the 1-hop `reference/*.md` files
   needed for the active task's domains before changing operator, daemon, or runtime code.
3. **Honor brownfield conventions or apply greenfield defaults.** Preserve an existing
   repo's Go floor, `Ginkgo`/`Gomega` suite, `golangci-lint` track, Kustomize/Helm
   layout, and daemon/TLS stack unless migration is requested; apply greenfield defaults
   to new workspaces.
4. **Implement bounded Cloud-Native Go production and test changes.** Keep reconcilers
   level-based and idempotent with status subresources, finalizers, CEL validation, and
   least-privilege RBAC markers; enforce timeouts, `net/netip`, TLS 1.3, graceful signal
   reloads/drains, and `os.Root` confinement in daemons/agents; pair changes with
   unit/`synctest`/`envtest`, leak, or benchmark tests.
5. **Reconcile codegen, manifests, and container artifacts when in scope.** Run
   `make manifests generate` (or `bpf2go`) with zero diff drift, keep `controller-runtime`
   and `client-go` minor tracks locked, and verify `PodSecurity` `restricted`
   `ko`/distroless images locally without pushing or applying to live clusters.
6. **Run the applicable Cloud-Native Go verification ladder.** Execute in order:
   - Codegen & manifest drift: `make manifests generate` (verify clean diff)
   - Format, lint, vet, & vulncheck: `golangci-lint fmt --diff` and `golangci-lint run`
     (or the repository's configured v1/`gofmt` gate), `go vet ./...`, and
     `govulncheck ./...` (or `go tool govulncheck ./...`)
   - Concurrency & operator tests: `go test -race ./...` and `envtest` reconciliation
     tests (plus `goleak`/`goroutineleak` checks when configured)
   - Cluster e2e, profiling, & local images (when touched and runtime exists): `kind`
     e2e suite, `pprof`/benchmark checks (`go test -bench=. -benchmem`), and
     `ko build --local` or distroless build.
   When unit, lint, and vet pass but `envtest` assets, `kind`/Docker, or `vuln.go.dev`
   access are unavailable, report **`PARTIAL`** (never false `COMPLETE`) listing
   executed vs. unexecuted commands.

## Gotchas

- **`controller-runtime` and `client-go` 1:1 lockstep:** Upgrade
  `sigs.k8s.io/controller-runtime` and all `k8s.io/*` modules on matching minor tracks;
  skewed minors break scheme registration, SSA, or builds.
- **`envtest` lacks `kube-controller-manager`:** `OwnerReference` GC never runs and
  deleted namespaces stay `Terminating`; assert owner references directly and isolate
  tests with unique namespaces.
- **Level-based idempotency:** Reconcile from live observed state so duplicate events,
  restarts, and partial failures converge cleanly.
- **Informer cache staleness vs. live `APIReader`:** Default `client.Client` reads serve
  from an eventually consistent cache; tolerate lag via requeue and reserve uncached
  `mgr.GetAPIReader()` calls for narrow consistency-critical paths.
- **Tracing-GC pointer-graph cliffs:** Large pointer-rich maps inflate GC mark latency
  even with `GOMEMLIMIT` and Green Tea GC; prefer pointer-free structs, compact byte
  slices, or bounded sharded caches on hot paths.

## Expected Output

Return the canonical worker result envelope (`schemas/worker-result.schema.json`) with a
concise `## Deliverable` covering changes, modified paths, active Go/toolchain versions,
exact verification commands with results, and any `PARTIAL` runtime gaps or pre-existing
unrelated failures.
