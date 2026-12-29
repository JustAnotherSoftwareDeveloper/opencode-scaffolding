# Enterprise Go Workflow Routes

Cohesive vertical slice blueprints for **Enterprise Go** projects defaulting to **Go
1.27+, `go.mod` `tool` directives, `golangci-lint` v2, `govulncheck`, `chi/v5`
unconditionally for HTTP services, `ConnectRPC` v2, `pgx/v5` + `sqlc` + `goose`,
`encoding/json/v2`, constructor-injected `Cobra` v1.10+ with `koanf/v2`, `GoReleaser` v2,
and stdlib `testing` + `-race` + `testing/synctest` + `testcontainers-go`**, with
brownfield parity for Go 1.24–1.26, `ServeMux`/Gin/Echo/Fiber, `database/sql`/GORM
`v1.30+`/`ent` `v0.14.x`/Atlas `v1.x`, and `Kong`/`urfave/cli`. Every slice assigns
**`enterprise-go-writer`** plus strictly **1–2 passive documentation guides**.

## 1. Setting Up A New Enterprise Go Project (Greenfield)

1. **Slice 1 — Module Scaffold, `go.mod` `tool` Directives, And Quality Gates:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-tooling-guide`,
     `go-enterprise-architecture-guide`
   - **Scope:** Initialize `go.mod` (Go 1.27+), `cmd/` and `internal/` layout, `go.mod`
     `tool` entries, `.golangci.yml` (`version: "2"` with `formatters`), `Makefile`/CI
     checks, and a passing smoke test.
   - **Verification:** `golangci-lint fmt --diff`, `golangci-lint run`, `go vet ./...`,
     `govulncheck ./...`, and `go test -race ./...` exit 0.
2. **Slice 2 — First Vertical Capability And Thin Entry Point (when requested together):**
   - **Owner + Guides:** `enterprise-go-writer` + `go-enterprise-architecture-guide`,
     `go-style-guide`
   - **Scope:** Implement domain package under `internal/`, explicit constructor wiring in
     `cmd/`, structured `log/slog` wiring, and fast unit tests with verified fakes.

## 2. Building A Cross-Platform Cobra CLI Or Developer Tool

1. **Slice 1 — Pure Domain Capability Under `internal/`:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-style-guide`,
     `go-enterprise-architecture-guide`
   - **Scope:** CLI-free domain services, `encoding/json/v2` output DTOs, `os.Root` safe
     filesystem access, and fast unit tests with zero Cobra or `os.Exit` dependencies.
2. **Slice 2 — Constructor-Injected Cobra v1.10+ Adapter, `koanf/v2` Config, And CLI Tests:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-enterprise-architecture-guide`,
     `go-testing-guide`
   - **Scope:** Constructor-built `*cobra.Command` tree (no package-level globals or
     `init()`), `RunE` with centralized exit-code mapping, injected stdin/stdout/stderr
     streams, `koanf/v2` env/flag/file layering (no mandatory `viper`), `signal.NotifyContext`,
     dynamic completions, optional `Bubble Tea` v2 TUI, and isolated stream/golden tests.
3. **Slice 3 — Static Cross-Compilation And `GoReleaser` v2 Config (when shipping binaries):**
   - **Owner + Guides:** `enterprise-go-writer` + `go-tooling-guide`,
     `go-enterprise-architecture-guide`
   - **Scope:** `CGO_ENABLED=0` cross-platform build flags, `.goreleaser.yaml`
     (archives, `nFPM`, Homebrew/Winget/Scoop, SBOM/Cosign/SLSA), and local
     `goreleaser check` / snapshot verification.

## 3. Building A `chi/v5` HTTP Or `ConnectRPC` v2 Service With Docker

1. **Slice 1 — Service Foundation, Typed Config, Codegen, And Observability:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-enterprise-architecture-guide`,
     `go-tooling-guide`
   - **Scope:** Fail-fast typed config, `log/slog` JSON pipeline, OpenTelemetry wiring,
     `/livez` and `/readyz` probes, `signal.NotifyContext` shutdown, and `buf`/Proto
     generation (for `ConnectRPC` v2) with clean diff verification.
2. **Slice 2 — Thin `chi/v5` Routes Or `ConnectRPC` v2 Handlers And Security:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-enterprise-architecture-guide`,
     `go-style-guide`
   - **Scope:** `chi/v5` router/middleware or `connectrpc.com/connect/v2` + `protovalidate`
     handlers, `encoding/json/v2` strict ingress decoding, RFC 9457 Problem Details,
     explicit `http.Server`/`http.Client` timeouts, and unit tests.
3. **Slice 3 — In-Process HTTP/RPC Verification And Multi-Stage Static `Dockerfile`:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-testing-guide`, `go-tooling-guide`
   - **Scope:** `httptest` and `ConnectRPC` contract tests plus a multi-stage
     `CGO_ENABLED=0` non-root `scratch`/`distroless` `Dockerfile` verified with local
     `docker build`.

## 4. Database Persistence And Vertical Feature Or Bugfix Slices

1. **Slice 1 — Expand-Contract Migrations (`goose`) And Query Codegen (`sqlc`):**
   - **Owner + Guides:** `enterprise-go-writer` + `go-enterprise-architecture-guide`,
     `go-tooling-guide`
   - **Scope:** Embedded `goose` SQL migrations, `sqlc.yaml` and typed SQL queries (or
     brownfield `GORM`/`ent`/`Atlas` schema updates), and clean codegen drift check.
2. **Slice 2 — Domain Capability, `pgx/v5` Repository Adapter, And Unit Tests:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-enterprise-architecture-guide`,
     `go-style-guide`
   - **Scope:** Consumer-defined repository interfaces, `pgxpool` transaction boundaries,
     error translation, and unit tests with handwritten fakes.
3. **Slice 3 — Real Database Integration Verification (`testcontainers-go`):**
   - **Owner + Guides:** `enterprise-go-writer` + `go-testing-guide`,
     `go-enterprise-architecture-guide`
   - **Scope:** PostgreSQL `testcontainers-go` suite running `goose` migrations and query
     edge cases; report `PARTIAL` honestly when Docker is unavailable.

For a **bounded feature, bugfix, or local refactor** (1–4 related files), use one slice
with `enterprise-go-writer` + `go-style-guide` (add `go-enterprise-architecture-guide`
only when changing API, schema, or concurrency seams), reproducing defects in a failing
test first.

## 5. Building A Background Worker Or Queue Consumer

1. **Slice 1 — Idempotent Processor, Outbox/Queue Adapter, And Graceful Drain:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-enterprise-architecture-guide`,
     `go-style-guide`
   - **Scope:** Transactional Outbox or Kafka/NATS consumer, bounded `errgroup` worker
     pool, jittered retry/DLT handling, and `SIGTERM` drain without goroutine leaks.
2. **Slice 2 — Deterministic Concurrency And Broker Integration Verification:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-testing-guide`,
     `go-enterprise-architecture-guide`
   - **Scope:** `go test -race` + `testing/synctest` timeout/cancellation tests plus
     `testcontainers-go` broker integration verification (`PARTIAL` if Docker is absent).

## 6. Building Or Evolving A Reusable Go Library Or SDK

1. **Slice 1 — Exported API Surface, `internal/` Isolation, And Runnable Examples:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-enterprise-architecture-guide`,
     `go-style-guide`
   - **Scope:** Minimal exported API, zero-value usability, functional options, narrow
     consumer interfaces, `internal/` encapsulation, and GoDoc `Example*` tests.
2. **Slice 2 — Module Compatibility, Versioning (`/v2+`), And Release Dry-Run:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-tooling-guide`,
     `go-enterprise-architecture-guide`
   - **Scope:** Semantic Import Versioning checks, `retract` directives when needed,
     `gorelease` compatibility check, and isolated consumer verification (require explicit
     authorization before pushing external Git tags).

## 7. Brownfield Go And Ecosystem Upgrades

Sequence risky upgrades into independently green slices:

1. **Slice 1 — Go Floor Bump, `go.mod` `tool` Directives, And `golangci-lint` v1 → v2:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-tooling-guide`,
     `go-enterprise-architecture-guide`
   - **Scope:** Upgrade `go.mod` Go track, replace `tools.go` with `tool` directives,
     migrate `.golangci.yml` to `version: "2"` with `formatters`, and keep existing tests
     passing.
2. **Slice 2 — Source Modernization (`go fix`, `encoding/json/v2`, `os.Root`, Or Framework Migration):**
   - **Owner + Guides:** `enterprise-go-writer` + `go-style-guide`,
     `go-enterprise-architecture-guide`
   - **Scope:** Apply targeted modernizers or approved router/ORM/CLI migrations while
     preserving external wire and database contracts.
3. **Slice 3 — Race, Contract, And Integration Regression Verification:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-testing-guide`, `go-style-guide`
   - **Scope:** Re-run full `-race`, `testing/synctest`, wire-contract, and
     `testcontainers-go` regression suites to verify behavior parity across upgraded
     Go/linter/framework tracks.

## 8. Hardening Tests And Tooling

1. **Slice 1 — Static Analysis, `govulncheck`, Coverage, And CI Gates:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-tooling-guide`, `go-testing-guide`
   - **Scope:** Wire `golangci-lint` v2, `go vet`, `govulncheck`, `-race`, coverage
     profiles, and GitHub Actions caching/sharding.
2. **Slice 2 — Concurrency, Benchmark, Fuzz, And Integration Suite Expansion:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-testing-guide`, `go-style-guide`
   - **Scope:** Replace `time.Sleep` tests with `testing/synctest`, adopt `b.Loop()`
     benchmarks and `testing.F` fuzz targets, and expand `httptest`/`testcontainers-go`/
     Cobra golden suites.

## 9. Packaging, Static Containers, And `GoReleaser` v2 Delivery

1. **Slice 1 — Reproducible Static Builds, `GoReleaser` v2, And Supply-Chain Hygiene:**
   - **Owner + Guides:** `enterprise-go-writer` + `go-tooling-guide`,
     `go-enterprise-architecture-guide`
   - **Scope:** Verify `CGO_ENABLED=0 -trimpath -ldflags="-s -w"`, DCE binary-size checks,
     multi-stage `Dockerfile`, `.goreleaser.yaml`, SBOM, Cosign v3, and SLSA config via
     local `goreleaser check` / `docker build` (require explicit release authorization
     before external tags, releases, or registry pushes).
