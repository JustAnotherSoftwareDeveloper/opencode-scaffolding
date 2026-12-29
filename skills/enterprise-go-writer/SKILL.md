---
name: enterprise-go-writer
description: "Use when creating, modifying, refactoring, testing, upgrading, configuring quality/dependencies, containerizing, or packaging any user Enterprise Go backend service, cross-platform CLI or dev tool, background worker, or reusable Go library."
selection:
  role: owner
  tags:
    actions: [write Go code, write Go tests, build Go CLI, configure Go modules, configure golangci-lint, upgrade Go service, package Go binary]
    inputs: [Go project, go.mod, feature or bugfix request, CLI specification, Go upgrade request]
    outputs: [Enterprise Go implementation, cross-platform Go CLI, verified Go tests, build and quality evidence]
    topics: [Enterprise Go, Go 1.27+, Cobra CLI, koanf v2, Bubble Tea v2, chi/v5, ConnectRPC v2, encoding/json/v2, pgx/v5, sqlc, goose, golangci-lint v2, govulncheck, testing/synctest, testcontainers-go, GoReleaser v2, Docker]
    environments: [Go service, Go CLI, Go dev tool, Go worker, Go library]
    constraints: [Enterprise Go scope, bounded authorized changes, verify locally with Go toolchain, respect existing project conventions]
  use_when:
    - "building, editing, testing, linting, upgrading, containerizing, or packaging a user Go service, CLI, worker, or library"
  not_for:
    - "Kubernetes operators, CRDs, webhooks, network proxies/daemons, host agents, or GC tuning (use cloud-native-go-writer)"
    - "planning or decomposing a Go project without edits (use go-domain-planning)"
    - "TinyGo bare-metal firmware, Go browser/WebAssembly frontends, or C/Rust eBPF kernel programs"
    - "creating or editing OpenCode repository helper scripts under scripts/ (use skill-script-*-writer)"
class: operation
---

# Enterprise Go Writer

Single operational owner for user **Enterprise Go** backend services, cross-platform
CLIs/dev tools, background workers, and reusable Go libraries targeting **Go 1.27+**
(with **Go 1.24–1.26** brownfield parity). Infers scope from the request or task packet
(greenfield scaffold, feature/bugfix + tests, `chi/v5` HTTP or `ConnectRPC` v2 APIs,
`pgx/v5` + `sqlc` + `goose` persistence, constructor-injected `Cobra` CLIs, Go/linter
upgrades, CI setup, Dockerfiles, `GoReleaser` v2 binaries, or module releases) — no mode
flag or cross-skill handoff is required.

Scope covers Go application and library workspaces (`.go`, `go.mod`, `go.work`,
`.golangci.yml`, `sqlc.yaml`, `buf.gen.yaml`, `.goreleaser.yaml`, migrations, and
Dockerfiles). Kubernetes operators, CRDs, webhooks, network daemons/proxies, host
agents, and deep runtime/GC tuning belong to `cloud-native-go-writer`; TinyGo firmware,
Go browser/WebAssembly frontends, and C/Rust eBPF kernel code are out of scope.

## Passive Guides By Domain

This skill stays intentionally thin; deep standards live in four orthogonal passive
documentation guides. Use the packet-assigned guide(s), or load only the 1–2 guides
needed for the active change via the `skill` tool (respecting the 0–3 documentation
budget and recording any extra load in `skillsLoaded.documentation`):

- **`go-style-guide`:** Code-level Go 1.24–1.27 craft — packages, interfaces/generics,
  `encoding/json/v2`, `os.Root`, goroutine lifecycles, `log/slog`, code-level test craft,
  and anti-slop patterns (e.g., `go-style-guide -> reference/errors-and-resource-safety.md`,
  `go-style-guide -> reference/concurrency-and-goroutine-lifecycles.md`).
- **`go-enterprise-architecture-guide`:** System design — `cmd/`/`internal/` layout,
  constructor-injected `Cobra` v1.10+ CLIs (`koanf` v2, `Bubble Tea` v2), `chi/v5` HTTP
  and `ConnectRPC` v2 APIs, `pgx/v5`/`sqlc`/`goose`, workers, OTel, security, and
  library APIs (e.g., `go-enterprise-architecture-guide -> reference/cli-and-dev-tool-architecture.md`,
  `go-enterprise-architecture-guide -> reference/http-and-rpc-apis.md`).
- **`go-tooling-guide`:** Tooling and delivery — `go.mod` `tool` directives,
  `golangci-lint` v2, `go vet`/`go fix`/`govulncheck`, `GoReleaser` v2/SLSA, static
  Dockerfiles, module releases, and `sqlc`/`buf` codegen (e.g.,
  `go-tooling-guide -> reference/linting-and-formatting-v2.md`,
  `go-tooling-guide -> reference/cross-compilation-goreleaser-and-supply-chain.md`).
- **`go-testing-guide`:** Test architecture — `-race`, `testing/synctest`, `b.Loop()`
  benchmarks, native fuzzing, `httptest`, `ConnectRPC`, `testcontainers-go`, and Cobra
  CLI test harnesses (e.g., `go-testing-guide -> reference/concurrency-and-synctest.md`,
  `go-testing-guide -> reference/enterprise-http-rpc-db-and-cli-testing.md`).

## Blocked Conditions

Return `BLOCKED:` before side effects only for genuine blockers:

- `BLOCKED: Missing target project or actionable behavior — specify the repository and requested outcome.`
- `BLOCKED: Request targets Kubernetes operators/CRDs/webhooks, network daemons/proxies, host agents, or runtime/GC tuning (use cloud-native-go-writer), or targets TinyGo, Go browser/WebAssembly frontends, or C/Rust eBPF kernel code outside Enterprise Go scope.`
- `BLOCKED: Missing required Go toolchain (<tool>), or missing Docker daemon when container build/execution is the primary deliverable, and installing it is outside scope (for testcontainers-go-only gaps, complete local checks and report PARTIAL).`
- `BLOCKED: Breaking exported Go module API, destructive database schema contraction, or unrequested framework/major-version migration requires explicit authorization.`
- `BLOCKED: External Git tag, Go module proxy release, GoReleaser distribution, or registry push requires explicit release authorization.`

## Procedure

1. **Inspect repository reality before editing.** Read `go.mod`, `go.work`,
   `.golangci.yml`, `Makefile`, `sqlc.yaml`, `buf.gen.yaml`, `.goreleaser.yaml`,
   migrations, `Dockerfile`, and affected tests. Confirm installed tools (`go version`,
   `golangci-lint version`) rather than trusting manifest claims alone.
2. **Consult the relevant passive guide(s).** Open only the 1-hop `reference/*.md` files
   needed for the active task's domains before changing design, tooling, or test suites.
3. **Honor brownfield conventions or apply greenfield defaults.** Preserve an existing
   repo's Go floor (`1.24`–`1.26`), router (`ServeMux`, Gin, Echo, Fiber), persistence
   (`database/sql`, GORM `v1.30+`, `ent` `v0.14+`, Atlas `v1.x`), CLI (`Kong`,
   `urfave/cli`), and `golangci-lint` v1 config unless migration is requested. For
   greenfield work, default to **Go 1.27+**, **`go.mod` `tool` directives**,
   **`golangci-lint` v2**, **`govulncheck`**, **`github.com/go-chi/chi/v5`**
   unconditionally for HTTP services, **`connectrpc.com/connect/v2`**,
   **`encoding/json/v2`**, **`github.com/jackc/pgx/v5`** + **`sqlc`** +
   **`github.com/pressly/goose`**, constructor-injected non-global **`Cobra` v1.10+**
   (lightweight env/`koanf` v2 config, no mandatory `viper`), **`GoReleaser` v2**, and
   stdlib **`testing` + `-race` + `testing/synctest` + `testcontainers-go`**.
4. **Implement bounded, idiomatic production and test changes.** Keep private packages
   under `internal/`, wire dependencies via constructors, pass `context.Context` first,
   bound every goroutine's lifecycle, handle errors once, and pair every behavior change
   with deterministic tests (reproducing defects first on bugfixes).
5. **Reconcile modules, codegen, migrations, and packaging when in scope.** Run
   `go mod tidy` and configured generators (`sqlc`, `buf`, `go tool ...`) with zero
   drift, write expand-contract SQL migrations, and validate static binaries or
   container builds locally without publishing externally.
6. **Run the Enterprise Go verification ladder and fix scoped failures.** Execute
   configured checks in order:
   - Formatting & linting: `golangci-lint fmt --diff` and `golangci-lint run` (or the
     repository's configured v1/`gofmt` gate)
   - Static & vulnerability checks: `go vet ./...` and `govulncheck ./...` (or
     `go tool govulncheck ./...` when tracked in `go.mod` `tool` directives)
   - Fast & race-checked tests: `go test -race ./...`
   - Integration tests (when touched): `testcontainers-go` PostgreSQL/broker suites
   - Packaging & container checks (when touched): `CGO_ENABLED=0 go build ./...`,
     `goreleaser check`, or `docker build`
   Distinguish scoped passes from pre-existing unrelated failures. Never report `COMPLETE`
   when unit, lint, and vet pass but `testcontainers-go` suites cannot run because Docker
   is unavailable (or `govulncheck` cannot reach `vuln.go.dev` without a local `-db`
   mirror) — report `PARTIAL` honestly.

## Gotchas

- **HTTP server and client timeouts:** Set `ReadHeaderTimeout`, `ReadTimeout`,
  `WriteTimeout` (or `WriteTimeout: 0` plus per-handler `http.ResponseController`
  deadlines for SSE/ConnectRPC streaming endpoints), and `IdleTimeout` on `http.Server`,
  and avoid zero-timeout `http.DefaultClient` in production paths.
- **Goroutine leaks:** Give every spawned goroutine a cancellation path and deterministic
  join (`errgroup`, `sync.WaitGroup`); reject fire-and-forget goroutines.
- **Cobra global state trap:** Build `*cobra.Command` trees via constructors with
  injected `InOrStdin()`/`OutOrStdout()`/`ErrOrStderr()` streams and `RunE`; reject
  package-level `var rootCmd` and `init()` flag registration.
- **`golangci-lint` v1 vs. v2 schema:** v2 configs require `version: "2"`, place
  formatters under a top-level `formatters:` block (`golangci-lint fmt`), and merge
  `stylecheck`/`gosimple` into `staticcheck`; keep v1 and v2 schemas separate.
- **`encoding/json/v2` strictness boundary:** v2 rejects invalid UTF-8 and duplicate
  object keys by default, yet still ignores unknown members unless
  `json.RejectUnknownMembers(true)` is passed on untrusted ingress DTOs.
- **`os.Root` version threshold:** Use Go 1.24+ `os.OpenRoot` to confine untrusted
  relative paths against symlink/traversal escapes; `(*os.Root).ReadFile` requires
  Go 1.25+ (use `root.Open` + `io.ReadAll` on Go 1.24).

## Expected Output

Return the canonical worker result envelope (`schemas/worker-result.schema.json`) with a
concise `## Deliverable` summarizing behavioral, architectural, tooling, or test changes,
modified paths, active `go version` and tool versions, exact verification commands run
with observed results, and any `PARTIAL` runtime gaps or pre-existing unrelated failures.
