---
name: go-domain-planning
description: "Use as a passive planning router for Enterprise Go and Cloud-Native Go projects: maps workflows across services, cross-platform CLIs, workers, libraries, Kubernetes operators, network daemons/proxies, host agents, runtime/GC tuning, and multi-binary cmd/ monorepos to vertical slices, contracts, operational owners, and passive Go guides."
selection:
  role: reference
  tags:
    actions: [plan Go project, plan Kubernetes operator, route Go workflow, slice Go tasks]
    inputs: [Go project request, Go CLI request, Kubernetes operator request, Go network daemon request, multi-binary Go monorepo request, Go upgrade request]
    outputs: [Go workflow route, Go slice plan, skill assignments]
    topics: [Enterprise Go, Cloud-Native Go, Go 1.27+, chi/v5, ConnectRPC v2, Cobra CLI, GoReleaser v2, Kubebuilder v4, controller-runtime, ReverseProxy, GOMEMLIMIT, skill routing]
    environments: [Go service, Go CLI, Go library, Kubernetes operator, Go network daemon, multi-binary Go monorepo]
    constraints: [passive planning reference, Enterprise and Cloud-Native Go scope, no side effects]
  use_when:
    - "planning, decomposing, or architecting work in an Enterprise Go, Cloud-Native Go, or multi-binary cmd/ Go repository"
  not_for:
    - "editing Go files, running Go/envtest commands, or packaging binaries (use enterprise-go-writer or cloud-native-go-writer)"
    - "TinyGo bare-metal firmware, Go browser/WebAssembly frontends, or C/Rust eBPF kernel programs beyond Go's cgo/eBPF boundary"
    - "creating or editing OpenCode repository helper scripts under scripts/ (use skill-script-*-writer)"
  supports: [breakdown-tasks, plan-writer, proposal]
class: planning
---

# Go Domain Planning Router

Passive multi-branch workflow router for planning and decomposing work across **Enterprise
Go** services, cross-platform CLIs/dev tools, background workers, and reusable libraries,
**Cloud-Native Go** Kubernetes operators, network daemons/proxies, TLS/mTLS services, host
agents, and container runtime/GC hot paths, and **multi-binary `cmd/` Go monorepos**. Pair
this router with `task-contract` for vertical slicing and with
`planning-pipeline-architecture` for upstream stage selection.

Scope covers Go 1.24–1.27+ applications, libraries, and infrastructure control planes.
TinyGo bare-metal firmware, Go browser/WebAssembly frontend frameworks, C/Rust eBPF
kernel-program authoring beyond Go's `cgo`/eBPF boundary, and OpenCode repository helper
scripts under `scripts/` (`skill-script-*-writer`) are out of scope.

## Branch Selection And 8-Skill Family Map

Keep every Go execution slice lean at **strictly 1 operational owner plus 1–2 passive
documentation guides** (well within `task-contract`'s live 0–3 documentation schema cap,
`schemas/task-packet.schema.json` `maxItems: 4` total):

- **Unified Planning Router — `go-domain-planning` (`planning`):** This multi-branch
  router mapping Go workflows to slices, contracts, and skill assignments.
- **Enterprise Go Operational Owner — `enterprise-go-writer` (`operation`):** Owns user
  Go backend services (`chi/v5`, `ConnectRPC` v2, `pgx/v5`/`sqlc`/`goose`), cross-platform
  CLIs and developer tools (`Cobra` v1.10+, `koanf/v2`, `Bubble Tea` v2), background
  workers, static Docker/`GoReleaser` v2 packaging, and reusable Go libraries/SDKs.
- **Cloud-Native Go Operational Owner — `cloud-native-go-writer` (`operation`):** Owns
  Kubernetes operators, controllers, CRDs, and webhooks (`Kubebuilder` v4,
  `controller-runtime`/`client-go`), network daemons, reverse proxies, TLS/mTLS/ACME
  services, OS daemons (`systemd`), host agents (`cgo`/`cilium/ebpf` Go control planes),
  and container runtime, GC, `pprof`, and `FlightRecorder` tuning.
- **Shared Core Documentation Guides (valid with either owner):**
  - `go-style-guide` (`documentation`) — Go 1.24–1.27 code craft, `encoding/json/v2`,
    `os.Root`, goroutine lifecycles, `log/slog`, code-level test craft, anti-LLM-slop
    patterns, and cloud-native/systems style deltas (`net/netip`, `sync.Pool`, `#cgo`,
    `Reconcile`).
  - `go-tooling-guide` (`documentation`) — `go.mod` `tool` directives, `go.work`,
    `golangci-lint` v2, `go vet`/`go fix`/`govulncheck`, CI, cross-compilation/
    `GoReleaser` v2/SLSA, static Dockerfiles/`ko`, module releases, `sqlc`/`buf`/
    `controller-gen`/`ent`/`bpf2go` codegen, and Kubebuilder/Kustomize packaging.
  - `go-testing-guide` (`documentation`) — Stdlib `testing`, `-race`, `testing/synctest`,
    `b.Loop()` benchmarks, `testing.F` fuzzing, `chi`/`ConnectRPC`/`testcontainers-go`/
    Cobra testing, `envtest`/`kind` (plus `Ginkgo`/`Gomega` brownfield parity), network
    chaos/TLS, and `goleak`/`goroutineleak`/`FlightRecorder` verification.
- **Branched Architecture Guides (strictly branch-specific):**
  - `go-enterprise-architecture-guide` (`documentation`, `enterprise-go-writer` only) —
    `cmd/`/`internal/` layout, constructor-injected `Cobra` v1.10+ CLIs (`koanf/v2`,
    `Bubble Tea` v2), `chi/v5` + `ConnectRPC` v2, `pgx/v5`/`sqlc`/`goose`, workers,
    observability, security, and library APIs.
  - `go-cloud-native-architecture-guide` (`documentation`, `cloud-native-go-writer`
    only) — Kubebuilder v4/`controller-runtime` reconcilers, CRD versioning/CEL/webhooks,
    `ReverseProxy`/network daemons, TLS/mTLS/ACME/SPIFFE, OS daemon lifecycles, Go
    1.25–1.27 runtime/GC tuning, `pprof`/`FlightRecorder`/`goroutineleak`, host agents/
    `cgo`/`cilium/ebpf` boundaries, and `PodSecurity` `restricted` topology.

Route standalone CLIs and developer tools to `enterprise-go-writer` (sharing
`go-tooling-guide` for `GoReleaser`/SLSA). For **multi-binary `cmd/` Go monorepos** (for
example, `cmd/operator` + `cmd/api` + `cmd/cli` sharing `internal/`), assign shared
`internal/` domain/wire contracts and `cmd/api`/`cmd/cli` slices to
`enterprise-go-writer`, and assign `cmd/operator` or daemon slices to
`cloud-native-go-writer` with an explicit contract handoff between slices.

## Quick Workflow Routing

### Enterprise Go Routes (`enterprise-go-writer`)

- **New Enterprise Go project scaffold:** `go-tooling-guide` +
  `go-enterprise-architecture-guide`
- **Cross-platform Cobra v1.10+ CLI or developer tool:** `go-enterprise-architecture-guide`
  + `go-style-guide` (swap in `go-tooling-guide` on `GoReleaser` v2/SLSA slices)
- **`chi/v5` HTTP or `ConnectRPC` v2 service, SQL layer, or worker (with Docker):**
  `go-enterprise-architecture-guide` + `go-style-guide` (swap in `go-tooling-guide` on
  `sqlc`/`buf`/Docker slices; swap in `go-testing-guide` on `testcontainers-go` slices)
- **Feature, bugfix, or local refactor:** `go-style-guide` (add
  `go-enterprise-architecture-guide` when changing APIs, schemas, or worker seams)
- **Brownfield Go or ecosystem upgrade (`golangci-lint` v1 → v2, `encoding/json/v2`):**
  `go-tooling-guide` + `go-enterprise-architecture-guide` (or `go-style-guide` for
  source modernization slices)
- **Enterprise test suite (`testing/synctest`, `testcontainers-go`, Cobra I/O):**
  `go-testing-guide` + `go-style-guide`
- **Tooling, CI, `GoReleaser` v2, or reusable Go library release:** `go-tooling-guide`
  (add `go-enterprise-architecture-guide` when shaping exported library APIs)

### Cloud-Native Go Routes (`cloud-native-go-writer`)

- **Kubebuilder v4 Kubernetes operator scaffold:** `go-tooling-guide` +
  `go-cloud-native-architecture-guide`
- **CRD versioning, CEL validation, and admission/conversion webhooks:**
  `go-cloud-native-architecture-guide` + `go-tooling-guide` (swap in `go-style-guide`
  on reconciler logic slices)
- **Network daemon, `ReverseProxy`, TLS/mTLS/ACME, or OS/`systemd` daemon:**
  `go-cloud-native-architecture-guide` + `go-style-guide`
- **Host agent or `cgo`/`cilium/ebpf` Go control plane:**
  `go-cloud-native-architecture-guide` + `go-style-guide` (swap in `go-tooling-guide` on
  `bpf2go` codegen slices)
- **Runtime, GC, `pprof`, `FlightRecorder`, or zero-alloc tuning:**
  `go-cloud-native-architecture-guide` + `go-testing-guide` (swap in `go-style-guide`
  for allocation-reduction refactors)
- **Operator, network chaos/TLS, or leak verification (`envtest`, `kind`, `goleak`):**
  `go-testing-guide` + `go-style-guide`
- **`ko`, distroless, Kustomize, or SLSA operator/daemon packaging:**
  `go-tooling-guide` + `go-cloud-native-architecture-guide`

## Default Precedence And Layout Posture

- **Brownfield first:** Preserve an existing repository's Go floor (`1.24`–`1.26`),
  router (stdlib `ServeMux`, Gin, Echo, Fiber), persistence (`database/sql`, GORM `v1.30+`,
  `ent` `v0.14.x`, Atlas `v1.x`), CLI (`Kong`, `urfave/cli`), `golangci-lint` v1 config,
  and `Ginkgo`/`Gomega` Kubebuilder suite unless migration is explicitly requested.
- **Enterprise Go greenfield default:** **Go 1.27+** + `go.mod` `tool` directives +
  `golangci-lint` v2 + `govulncheck` + **`chi/v5` unconditionally for HTTP services** +
  **`ConnectRPC` v2** + **`pgx/v5` + `sqlc` + `goose`** + **`encoding/json/v2`** +
  constructor-injected global-free **`Cobra` v1.10+** with **`koanf/v2`** (no mandatory
  `viper`; `Bubble Tea` v2 for TUIs) + **`GoReleaser` v2** + stdlib `testing` / `-race` /
  `testing/synctest` / `testcontainers-go`.
- **Cloud-Native Go greenfield default:** **Go 1.27+** + **Kubebuilder v4** +
  **`controller-runtime` and `client-go` in 1:1 minor-version lockstep** + CEL CRD
  validation ahead of webhooks + stdlib **`testing` + `envtest`** (`Ginkgo`/`Gomega`
  brownfield parity) + **`ko`/distroless/SLSA** multi-arch packaging + Go 1.25–1.27
  runtime controls (cgroup `GOMAXPROCS`, `GOMEMLIMIT`, Green Tea GC, `FlightRecorder`,
  `goroutineleak`).

## Reference Files

- [Enterprise Go Workflow Routes](reference/enterprise-workflow-routes.md) — Vertical
  slice blueprints, `1 owner + 1–2 passive docs` assignments, and verification gates for
  Enterprise Go services, CLIs, workers, libraries, upgrades, testing, and packaging.
- [Cloud-Native Go Workflow Routes](reference/cloud-native-workflow-routes.md) — Vertical
  slice blueprints, `1 owner + 1–2 passive docs` assignments, and verification gates for
  Kubernetes operators, CRDs/webhooks, network/OS daemons, TLS/mTLS, GC tuning, host
  agents, `envtest`/`kind`, and `ko`/Kustomize packaging.
- [Request Decompression And Contracts](reference/request-decompression-and-contracts.md) —
  Unpacking ambiguous Go requests, multi-binary `cmd/` Go monorepo slicing, six
  artifact/evidence layers per branch with `PARTIAL` rules, and required `sharedContracts`
  and per-task `contracts` fields.
