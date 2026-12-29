# Request Decompression And Contracts

Use this reference when a Go request compresses multiple architectural decisions into
shorthand, when slicing a multi-binary `cmd/` Go monorepo across Enterprise and
Cloud-Native branches, or when authoring `planningContext.sharedContracts`, per-task
`contracts`, and `verification` entries.

## Decompressing Ambiguous Go Requests

Clarify or record explicit assumptions before slicing whenever a request uses broad
shorthand:

- **"Build a Go platform with an operator, API server, and CLI" (Multi-Binary `cmd/` Go Monorepo):**
  1. Lock shared module layout (`go.mod` or `go.work`) and shared `internal/` contract
     packages (wire DTOs, Protobuf/OpenAPI schemas, domain types — reserving `pkg/` only
     for genuine external Go module consumers) first on **`enterprise-go-writer`**
     (`go-enterprise-architecture-guide` + `go-tooling-guide`).
  2. Assign `cmd/api`, `cmd/cli`, SQL persistence, and shared business packages under
     `internal/` to **`enterprise-go-writer`** (with 1–2 passive guides per slice).
  3. Assign `cmd/operator`, CRD/webhook packages, and network/host daemon binaries under
     `cmd/` to **`cloud-native-go-writer`** (with 1–2 passive guides per slice), consuming
     the published `internal/` or wire-schema contract handoff.
  4. Keep delivery pipelines aligned by artifact owner (`GoReleaser` v2 CLI builds on
     `enterprise-go-writer`; `ko`/Kustomize operator bundles on `cloud-native-go-writer`).
     Never merge `enterprise-go-writer` and `cloud-native-go-writer` into one mixed-owner
     task packet.
- **"Build a Go CLI and distribute it everywhere":** Separate pure `internal/` domain
  logic (`go-style-guide` + `go-enterprise-architecture-guide`), constructor-injected
  `Cobra` v1.10+ + `koanf/v2` adapter and isolated stream/golden tests
  (`go-enterprise-architecture-guide` + `go-testing-guide`), and local `GoReleaser` v2 +
  SBOM/SLSA verification (`go-tooling-guide`). Keep external tag/release publishing gated
  behind explicit release authorization.
- **"Make our Go service production ready":** Unpack into ordered slices covering
  (a) error, timeout, `os.Root`, and goroutine-lifecycle hardening (`go-style-guide`),
  (b) `chi/v5`/`ConnectRPC` v2 + `pgx/v5`/`sqlc`/`goose` + `log/slog`/OTel + non-root
  `Dockerfile` (`go-enterprise-architecture-guide` / `go-tooling-guide`), (c) `golangci-lint`
  v2 + `govulncheck` CI (`go-tooling-guide`), and (d) `-race` + `testing/synctest` +
  `testcontainers-go` (`go-testing-guide`).
- **"Build a Kubernetes operator for X":** Separate Kubebuilder v4 scaffold +
  `controller-runtime`/`client-go` lockstep (`go-tooling-guide` +
  `go-cloud-native-architecture-guide`), CRD/CEL/conversion webhooks, level-based
  reconciler + finalizers (`go-cloud-native-architecture-guide` + `go-style-guide`),
  `envtest`/`kind` verification (`go-testing-guide`), and `ko`/Kustomize local build
  (`go-tooling-guide`). Keep live cluster apply gated behind explicit authorization.
- **"Fix tail latency or memory spikes in our Go proxy/daemon":** Separate baseline
  `b.Loop()` + `pprof`/`FlightRecorder`/`goroutineleak` capture (`go-testing-guide` +
  `go-cloud-native-architecture-guide`), allocation/pointer-graph/GC tuning
  (`go-cloud-native-architecture-guide` + `go-style-guide`), and `benchstat` +
  `GOMEMLIMIT` stress verification (`go-testing-guide`).
- **"Ship a Go library, container, or operator release":** Always split local artifact,
  `gorelease`, `goreleaser check`, `docker build`, `ko build --local`, and
  `kustomize build` checks from external Git tags, Go module proxy publication, container
  registry pushes, or live `kubectl apply`/`helm upgrade`.

## Six Distinct Artifact And Evidence Layers Per Branch

A green check at an earlier layer never proves a later layer — name the exact layer and
command in each task's `verification` field:

### Enterprise Go Evidence Layers

1. **Module & Tool Manifests (`go.mod`, `go.work`, `.golangci.yml`, `sqlc.yaml`, `buf.gen.yaml`, `.goreleaser.yaml`):**
   Declares Go version floor, `tool` directives, and pipeline config; does not prove
   compilation or fresh generated code.
2. **Codegen Drift, Format, Lint, Vet, & Vulncheck (`sqlc`/`buf` clean diff, `golangci-lint fmt --diff`, `golangci-lint run`, `go vet ./...`, `govulncheck ./...`):**
   Proves static hygiene, generated-file parity, and reachable-vulnerability checks; does
   not prove runtime behavior or race freedom.
3. **Build & Cross-Compilation (`go build ./...`, `CGO_ENABLED=0 GOOS=... GOARCH=... go build`):**
   Proves type checking and static-binary portability; does not prove concurrency or SQL
   correctness.
4. **Unit, Race, & Deterministic Concurrency Tests (`go test -race ./...` with `testing/synctest` and Cobra stream/golden tests):**
   Proves domain logic, data-race freedom, and CLI UX contracts; hides real PostgreSQL or
   broker defects.
5. **Integration, Benchmark, & Fuzz Suites (`testcontainers-go` Postgres/broker suites, `go test -bench=. -benchmem`, `testing.F` fuzzing):**
   Proves real `goose` migrations, SQL queries, HTTP/RPC wire contracts, and performance
   budgets. Report **`PARTIAL`** (never `COMPLETE`) when Docker is absent for
   `testcontainers-go`.
6. **Packaged Artifacts & Containers (`goreleaser check`, `docker build`, `gorelease` / clean consumer check):**
   Proves static binary metadata, non-root image builds, and exported module compatibility
   without external publishing.

### Cloud-Native Go Evidence Layers

1. **Operator & Daemon Manifests (`go.mod` `controller-runtime`/`client-go` lockstep, `PROJECT`, `config/`, `.ko.yaml`, `systemd` units):**
   Declares API versions, RBAC, and deployment topology; does not prove manifests match
   current Go API types.
2. **Codegen Drift, Format, Lint, Vet, & Vulncheck (`make manifests generate` or `go tool bpf2go` clean diff, `golangci-lint fmt --diff`, `golangci-lint run`, `go vet ./...`, `govulncheck ./...`):**
   Proves CRD/deepcopy/RBAC/eBPF-binding parity and static security; does not prove API
   server admission or reconciliation convergence.
3. **Build, Escape Analysis, & Static Compilation (`CGO_ENABLED=0 go build ./...`, `-gcflags=-m` where tuned):**
   Proves compilation and allocation posture; does not prove concurrent safety or cluster
   behavior.
4. **Unit, Race, Chaos/TLS, & Leak Tests (`go test -race ./...`, `testing/synctest`, `net.Pipe()` fault/mTLS tests, `goleak`/`goroutineleak`):**
   Proves reconciler helpers, proxy/TLS fault tolerance, and goroutine cleanup; hides real
   `kube-apiserver` CEL/webhook and etcd semantics.
5. **Control-Plane `envtest`, Benchmarks, & Profiling (`setup-envtest` + stdlib `testing` or brownfield `Ginkgo`/`Gomega`, `benchstat`, `FlightRecorder`/`GOMEMLIMIT` stress):**
   Proves API-server admission, CRD schema validation, and latency/memory ceilings (noting
   `envtest` lacks `OwnerReference` GC and namespace reclamation). Report **`PARTIAL`**
   when `setup-envtest` binaries are unavailable in an air-gapped environment.
6. **Cluster E2E & Cloud-Native OCI Delivery (`kind` e2e suite, `ko build --local` or distroless build, `kustomize build`):**
   Proves multi-controller convergence and `PodSecurity` `restricted` image startup
   without pushing or applying to live clusters. Report **`PARTIAL`** when `kind` or
   container runtimes are absent.

## What Go Task Contracts Must Pin

Populate `planningContext.sharedContracts` and per-task `contracts` with concrete facts:

- **Branch, Skill Budget, & Toolchain:** Enterprise Go vs. Cloud-Native Go (or explicit
  per-binary split in multi-binary `cmd/` monorepos), strict `1 owner + 1–2 passive docs`
  skill budget per slice (within `task-contract`'s live `0–3` documentation schema cap,
  `schemas/task-packet.schema.json` `maxItems: 4` total), `go.mod` Go version floor
  (`1.27+` greenfield vs. `1.24`–`1.26` brownfield), `go.mod` `tool` directives, and
  `golangci-lint` major track (`v2` vs. brownfield `v1`).
- **Module, Package, & Monorepo Boundaries:** Module path, `cmd/<binary>` entry points,
  `internal/` package ownership, `pkg/` export discipline, and explicit contract handoffs
  between `enterprise-go-writer` and `cloud-native-go-writer` slices.
- **API, Wire, Schema, & Runtime Contracts:** HTTP/RPC stack (`chi/v5`, `ConnectRPC` v2,
  `encoding/json/v2`, or brownfield router), persistence stack (`pgx/v5`/`sqlc`/`goose` or
  brownfield `database/sql`/GORM/`ent`/Atlas), CLI flags/streams/exit codes (`Cobra`
  v1.10+ + `koanf/v2`), or Kubernetes API group/version/kind, CRD CEL/conversion-webhook
  rules, RBAC scope, `controller-runtime`/`client-go` 1:1 minor lockstep, and daemon
  signal/reload/TLS/runtime contracts.
- **Exact Verification Commands, `PARTIAL` Honesty, & Release Gates:** Repo-root commands
  per evidence layer, mandatory `PARTIAL` reporting whenever Docker, `setup-envtest`
  assets, `kind` clusters, or `vuln.go.dev` (without a local `-db` mirror for
  `govulncheck`) cannot run, and explicit authorization requirements before external Git
  tags, GoReleaser publications, registry pushes, or live cluster applies.
