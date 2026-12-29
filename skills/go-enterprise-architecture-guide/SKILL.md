---
name: go-enterprise-architecture-guide
description: "Use as passive guidance for Enterprise Go system architecture: cmd/internal composition, Cobra v1.10+ CLIs with koanf v2 and Bubble Tea v2, chi/v5 HTTP and ConnectRPC v2 APIs, pgx/v5/sqlc/goose persistence, background workers, graceful shutdown and runtime fundamentals, slog/OpenTelemetry observability, OWASP/os.Root security, and reusable Go library APIs."
selection:
  role: reference
  tags:
    actions: [architect Go service, design Go CLI, design chi HTTP service, design ConnectRPC service, design pgx persistence, design Go background worker, design Go library API]
    inputs: [Go service architecture requirements, Go CLI design, HTTP or RPC API requirements, SQL persistence requirements, Go library API design]
    outputs: [Enterprise Go architecture guidance]
    topics: [Enterprise Go architecture, cmd internal layout, Cobra v1.10+, koanf v2, Bubble Tea v2, chi/v5, ConnectRPC v2, encoding/json/v2, pgx/v5, sqlc, goose, GORM v1.30+, ent, Atlas, Transactional Outbox, OpenTelemetry, os.Root, Go library API]
    environments: [Go service, Go CLI, Go worker, Go library, Linux container]
    constraints: [passive reference, Enterprise Go scope, preserve existing brownfield architecture unless migrating]
  use_when:
    - "designing Enterprise Go layout, Cobra v1.10+ CLIs, chi/v5 HTTP or ConnectRPC v2 APIs, or pgx/sqlc/goose persistence"
    - "designing Enterprise Go background workers, graceful shutdown, slog/OpenTelemetry observability, security, or libraries"
  not_for:
    - "Kubernetes operators, network daemons/proxies, host agents, or deep GC/pprof tuning (use go-cloud-native-architecture-guide)"
    - "code-level Go idioms, error handling, goroutine style, or unit-test craft (use go-style-guide)"
    - "go.mod tools, golangci-lint v2, govulncheck, GoReleaser, Dockerfiles, ko, codegen, or releases (use go-tooling-guide)"
    - "Go test suite architecture, testing/synctest, testcontainers-go, envtest, or CLI/HTTP test harnesses (use go-testing-guide)"
    - "TinyGo bare-metal firmware, Go browser/WebAssembly frontends, or C/Rust eBPF kernel programs beyond Go's cgo/eBPF boundary"
    - "OpenCode repository scripts under scripts/ (use skill-script-python-writer or skill-script-node-writer)"
  supports: [enterprise-go-writer]
class: documentation
---

# Enterprise Go Architecture Guide

Passive architectural reference for designing production-grade **Enterprise Go**
services, single-binary CLIs, background workers, and reusable libraries — defaulting
on greenfield projects to **Go 1.27+** (with **Go 1.24–1.26** brownfield parity),
**`github.com/go-chi/chi/v5`** (`v5.5+`) unconditionally for HTTP services,
**`connectrpc.com/connect/v2`**, **`encoding/json/v2`**, **`github.com/jackc/pgx/v5`**
+ **`sqlc`** + **`github.com/pressly/goose`**, and constructor-injected
**`github.com/spf13/cobra`** (`v1.10+`) with **`github.com/knadh/koanf/v2`**.

Preserve an existing repository's router (stdlib `ServeMux`, Gin, Echo, Fiber),
persistence layer (`database/sql`, GORM, `ent`, Atlas), CLI framework (Kong,
`urfave/cli`), and layout unless migration is explicitly requested.

## Reference Files

- [Project Layout And Composition](reference/project-layout-and-composition.md) —
  `cmd/` and `internal/` module layout, multi-binary repositories, thin `main.go`
  composition roots, explicit constructor wiring, and consumer-defined interfaces.
- [CLI And Dev-Tool Architecture](reference/cli-and-dev-tool-architecture.md) —
  Flagship **Cobra v1.10+** constructor-injected trees (zero globals/`init()`),
  `RunE` centralized exit-code mapping, `koanf/v2` config layering without `viper`,
  `clig.dev` UX, `Kong` v1 and `urfave/cli` parity, and **Bubble Tea v2** TUIs.
- [HTTP And RPC APIs](reference/http-and-rpc-apis.md) — Unconditional **`chi/v5`**
  greenfield HTTP routing, **`ConnectRPC` v2** + `protovalidate` + native
  `http.Protocols` h2c, `encoding/json/v2`, RFC 9457 Problem Details, strict server and
  client timeouts, and brownfield router parity.
- [Databases And Migrations](reference/databases-and-migrations.md) — **`pgx/v5`** +
  **`sqlc`** + **`goose`** greenfield default, transaction boundaries, and verified
  brownfield `database/sql`, **GORM v1.30+**, **`ent` v0.14.x**, and **Atlas v1.x**
  (`ariga.io/atlas/atlasexec`) parity.
- [Background Workers And Resilience](reference/background-workers-and-resilience.md) —
  Transactional Outbox, idempotent Kafka/NATS/queue consumers with DLTs, bounded worker
  pools, jittered retries, circuit breaking, and graceful drain.
- [Concurrency And Runtime Fundamentals](reference/concurrency-and-runtime-fundamentals.md) —
  Service-level request timeouts, `signal.NotifyContext` graceful shutdown, backpressure
  shedding, `errgroup.WithContext`, and container `GOMAXPROCS` / `GOMEMLIMIT` basics.
- [Observability And Logging](reference/observability-and-logging.md) — Structured
  `log/slog` JSON pipelines, OpenTelemetry OTLP tracing and metrics, Prometheus
  cardinality discipline, and separated `/livez` and `/readyz` probes.
- [Security, Config, And Docker](reference/security-config-and-docker.md) — Fail-fast
  typed configuration, `os.Root` filesystem confinement, OIDC/JWT and TLS hardening,
  secret hygiene, and non-root read-only container runtime posture.
- [Library API And Compatibility](reference/library-api-and-compatibility.md) —
  Exported API minimalism, `internal/` isolation, zero-value usability, functional
  options, backward-compatible `v1.x` evolution, and dependency hygiene.

## Cross-Skill Boundaries

- **Build, release, Docker, and codegen mechanics:** Load `go-tooling-guide` for
  `GoReleaser` v2 (`go-tooling-guide -> reference/cross-compilation-goreleaser-and-supply-chain.md`),
  static Dockerfiles and `ko` (`go-tooling-guide -> reference/containers-distroless-and-ko.md`),
  `sqlc`/`buf`/`ent` codegen (`go-tooling-guide -> reference/codegen-sqlc-buf-and-kubebuilder.md`),
  and `/v2+` module releases (`go-tooling-guide -> reference/module-versioning-and-releases.md`).
- **Code-level Go craft:** Load `go-style-guide` for goroutine/channel rules
  (`go-style-guide -> reference/concurrency-and-goroutine-lifecycles.md`), JSON/DTO
  craft (`go-style-guide -> reference/data-modeling-and-boundaries.md`), and `slog`/error
  idioms.
- **Test suites and harnesses:** Load `go-testing-guide` and consult
  `go-testing-guide -> reference/enterprise-http-rpc-db-and-cli-testing.md` for
  `chi/v5`, `ConnectRPC`, `testcontainers-go`, and Cobra CLI test harnesses.
- **Cloud-native infrastructure and runtime tuning:** Route Kubernetes operators, CRDs,
  reverse proxies, OS/TLS daemons, host agents, and deep GC/`pprof`/`FlightRecorder`
  tuning to `go-cloud-native-architecture-guide`.
