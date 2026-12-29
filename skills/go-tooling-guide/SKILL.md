---
name: go-tooling-guide
description: "Use as passive guidance for Go tooling and delivery across Enterprise and Cloud-Native Go: go.mod tool directives and workspaces, golangci-lint v2, go vet/go fix/govulncheck, CI and dependency governance, cross-compilation/GoReleaser v2/SLSA, static Dockerfiles and ko, module releases, codegen drift checks, and Kubebuilder/Kustomize operator packaging."
selection:
  role: reference
  tags:
    actions: [configure Go modules, configure golangci-lint, configure govulncheck, configure GoReleaser, package Go binary, configure Go codegen, package Kubernetes operator]
    inputs: [go.mod, go.work, .golangci.yml, .goreleaser.yaml, Dockerfile, .ko.yaml, sqlc.yaml, buf.gen.yaml, Makefile, packaging request]
    outputs: [Go tooling and delivery configuration guidance]
    topics: [go.mod tool directives, go.work, golangci-lint v2, go vet, go fix, govulncheck, GoReleaser v2, Cosign v3, SLSA, distroless, ko, sqlc, buf, controller-gen, bpf2go, Kubebuilder v4]
    environments: [Go service, Go CLI, Go library, Kubernetes operator, Go network daemon]
    constraints: [passive reference, Go-only scope, preserve existing repo tooling unless migrating]
  use_when:
    - "configuring Go modules, workspaces, tool directives, golangci-lint v2, go vet, go fix, govulncheck, or Go CI"
    - "packaging static Go binaries, GoReleaser v2, Dockerfiles, ko, module releases, codegen, or K8s operators"
  not_for:
    - "code-level Go idioms, error handling, concurrency style, or unit-test craft (use go-style-guide)"
    - "Enterprise Go service, CLI, SQL, or library architecture (use go-enterprise-architecture-guide)"
    - "Kubernetes operator, network daemon, TLS, or runtime/GC architecture (use go-cloud-native-architecture-guide)"
    - "Go test suite architecture, testing/synctest, testcontainers-go, or envtest setup (use go-testing-guide)"
    - "TinyGo firmware, Go browser/Wasm frontends, or C/Rust eBPF kernel programs beyond Go's cgo/eBPF boundary"
    - "OpenCode repository scripts under scripts/ (use skill-script-python-writer or skill-script-node-writer)"
  supports: [enterprise-go-writer, cloud-native-go-writer]
class: documentation
---

# Go Tooling Guide

Passive reference for modern Go build toolchains, module governance, static analysis,
security auditing, cross-platform release engineering, container builds, code
generation, and Kubernetes operator packaging across **Enterprise Go** and
**Cloud-Native Go**.

Preserve an existing repository's Go version floor, `golangci-lint` major track,
container build system, and codegen pipeline unless migration is explicitly requested.
For greenfield work, default to **Go 1.27+** (with **Go 1.24+** brownfield parity),
`go.mod` `tool` directives, **`golangci-lint` v2**, standalone **`govulncheck`**,
static **`CGO_ENABLED=0`** builds, **`GoReleaser` v2**, and **`ko`** or distroless
containers.

## Shared Core References

- [Modules, Workspaces, And Tool Directives](reference/modules-workspaces-and-tool-directives.md) —
  Go 1.24+ `go.mod` `tool` directives replacing `tools.go`, `go.work` multi-module
  workspaces, `ignore`, `GOAUTH`, and Go 1.27+ `go mod tidy` consolidation.
- [Linting And Formatting V2](reference/linting-and-formatting-v2.md) —
  `golangci-lint` v2 breaking schema (`version: "2"`, `formatters` split +
  `golangci-lint fmt`, `linters.default`, `staticcheck` merge), `golangci-lint migrate`,
  and `gofumpt`.
- [Vet, Modernizers, And Vulncheck](reference/vet-modernizers-and-vulncheck.md) —
  `go vet` built-in analyzers, Go 1.26+ `go fix` modernizers (`//go:fix inline`), and
  standalone `govulncheck` reachability scanning.
- [Dependency Governance And CI](reference/dependency-governance-and-ci.md) —
  Stdlib-first selection rubric, `go.sum` checksum DB verification, `go version -m -json`,
  and ordered GitHub Actions CI gates.

## Single-Binary And Packaging References

- [Cross-Compilation, GoReleaser, And Supply Chain](reference/cross-compilation-goreleaser-and-supply-chain.md) —
  Static `CGO_ENABLED=0` flags, `-trimpath -ldflags="-s -w"`, DCE binary-size traps
  (`text/template`), `GoReleaser` v2 (`ko`, `nFPM`, Homebrew/Winget/Scoop/Krew), SBOMs,
  Cosign v3 signing, and SLSA provenance.
- [Containers, Distroless, And Ko](reference/containers-distroless-and-ko.md) —
  Multi-stage static Dockerfiles with BuildKit cache mounts, `distroless`/`scratch`
  runtime selection, and `ko` daemonless multi-arch OCI builds.
- [Module Versioning And Releases](reference/module-versioning-and-releases.md) —
  Semantic Import Versioning (`/v2+`), `retract` directives, `gorelease` compatibility
  checks, VCS build metadata, and Go Module Proxy immutability.

## Codegen And Cloud-Native References

- [Codegen With Sqlc, Buf, And Kubebuilder](reference/codegen-sqlc-buf-and-kubebuilder.md) —
  Deterministic codegen and CI drift checks for `sqlc`, `buf` + ConnectRPC v2,
  `controller-gen`, `ent` (`v0.14+`), and `cilium/ebpf` `bpf2go`.
- [Kubernetes Manifests And Operator Packaging](reference/k8s-manifests-and-operator-packaging.md) —
  Kubebuilder v4 `Makefile` hygiene, `controller-runtime`/`client-go` 1:1 minor-version
  lockstep upgrades, Kustomize overlays, and Helm/OLM operator packaging.
