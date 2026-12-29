---
name: go-style-guide
description: "Use as passive guidance for Go 1.24–1.27 source-code craft across Enterprise and Cloud-Native Go: Google/Uber/Effective Go canon, packages and visibility, interfaces and generics, encoding/json/v2 and data boundaries, errors and os.Root resource safety, goroutine lifecycles, slices/maps/iter, log/slog and GoDoc, code-level testing craft, anti-LLM-slop patterns, and cloud-native/systems style deltas."
selection:
  role: reference
  tags:
    actions: [write Go code, review Go code, refactor Go code]
    inputs: [Go source file, Go unit test, code review target]
    outputs: [Go source style guidance]
    topics: [Go 1.24–1.27, idiomatic Go, interfaces, generics, encoding/json/v2, os.Root, goroutines, channels, sync/atomic, log/slog, GoDoc, table-driven tests, net/netip, sync.Pool, cgo, Reconcile idioms, anti-slop]
    environments: [Go service, Go CLI, Go library, Kubernetes operator, Go network daemon]
    constraints: [passive reference, Go-only scope, preserve existing repo conventions]
  use_when:
    - "writing, refactoring, or reviewing Go source files or code-level Go unit tests"
  not_for:
    - "configuring go.mod tools, golangci-lint v2, go vet, govulncheck, GoReleaser, Dockerfiles, or ko (use go-tooling-guide)"
    - "Go test suite architecture, testing/synctest, fuzzing, testcontainers-go, envtest, or kind (use go-testing-guide)"
    - "Enterprise Go service, CLI, HTTP/RPC, SQL, worker, or library architecture (use go-enterprise-architecture-guide)"
    - "Kubernetes operator/CRD, network daemon, TLS, or runtime/GC architecture (use go-cloud-native-architecture-guide)"
    - "TinyGo firmware, Go browser/Wasm frontends, or C/Rust eBPF kernel programs beyond Go's cgo/eBPF boundary"
    - "OpenCode repository scripts under scripts/ (use skill-script-python-writer or skill-script-node-writer)"
  supports: [enterprise-go-writer, cloud-native-go-writer]
class: documentation
---

# Go Style Guide

Passive code-level reference for writing idiomatic, race-free, maintainable **Go 1.24–1.27**
source code and unit tests across **Enterprise Go** and **Cloud-Native Go**.

## Base Canon And Modern Stdlib Preference

Anchor code-level judgment on three established Go style authorities without repeating
language basics:

- **Google Go Style Guide:** Optimize for **Clarity**, **Simplicity**, and **Least
  Mechanism** (solve with core language features first, standard library second, and
  third-party dependencies last).
- **Uber Go Style Guide (Modernized):** Enforce compile-time interface assertions,
  zero-value mutexes, defensive boundary copies, channel sizing of `0` or `1`, handling
  errors once, functional options, and eliminating `init()`, mutable package globals,
  and fire-and-forget goroutines. Prefer modern stdlib primitives (typed `sync/atomic`
  wrappers, `log/slog`, `slices`, `maps`, `errors.Join`) over legacy third-party Uber
  wrappers (`go.uber.org/atomic`) to honor Least Mechanism.
- **Effective Go:** Favor short package-qualified names without stutter, consistent
  method receiver types, useful zero values, and deliberate embedding.

## Tool-Enforced Versus Prose-Guided Boundary

Delegate formatting (`gofumpt`, `goimports`), lint rule enforcement (`golangci-lint` v2),
built-in `go vet` analyzers, Go 1.26+ `go fix` modernizers, and `govulncheck`
reachability scanning to `go-tooling-guide -> reference/linting-and-formatting-v2.md`
and `go-tooling-guide -> reference/vet-modernizers-and-vulncheck.md`. This guide covers
API design, data boundaries, goroutine lifecycles, error semantics, code-level test
craft, and cloud-native/systems idioms that static analyzers cannot decide for you.

## Conflict Precedence

When conventions conflict inside an existing repository, apply them in this order:

- **Public API and wire contracts:** Preserve exported Go signatures, module import
  paths, JSON/Protobuf wire fields, and Kubernetes CRD schemas before style edits.
- **Repository toolchain configuration:** Follow the project's `go.mod` Go version floor
  and `.golangci.yml` settings.
- **Local package conventions:** Match surrounding package style unless a refactor is
  explicitly requested.
- **Go 1.27+ defaults below:** Apply these standards to greenfield code (preserving
  Go 1.24–1.26 syntax when constrained by a repository's `go.mod` floor).

## Shared Core Reference Files

- [Packages, Visibility, And Layout](reference/packages-visibility-and-layout.md) —
  Short non-stuttering package names, `internal/` boundaries, eliminating `init()` and
  mutable globals, file organization, and receiver naming.
- [Interfaces, Generics, And Types](reference/interfaces-generics-and-types.md) —
  Consumer-side small interfaces, compile-time `var _ I = (*T)(nil)` checks, typed-nil
  traps, embedding discipline, functional options, Go 1.24+ generic aliases, and
  Go 1.27+ generic methods.
- [Data Modeling And Boundaries](reference/data-modeling-and-boundaries.md) —
  Zero-value usability, Go 1.27+ `encoding/json/v2` and `jsontext` strict defaults,
  Go 1.26+ `new(expr)` optional pointers, defensive slice/map copies, and `time` safety.
- [Errors And Resource Safety](reference/errors-and-resource-safety.md) — Handle errors
  once, `%w` wrapping, `errors.Is`/`errors.AsType`/`errors.Join`, `defer` cleanup,
  Go 1.24+ `os.Root` traversal safety, and panic boundaries.
- [Concurrency And Goroutine Lifecycles](reference/concurrency-and-goroutine-lifecycles.md) —
  Explicit goroutine ownership, `context.Context` first-arg discipline, `errgroup` and
  `wg.Go`, channel sizing (`0` or `1`), zero-value mutexes, and typed `sync/atomic`.
- [Collections, Strings, And Stdlib](reference/collections-strings-and-stdlib.md) —
  `slices`/`maps`/`iter` (`iter.Seq`), capacity preallocation, `strings.Cut`/
  `strings.SplitSeq`, `strconv` vs. `fmt`, and `net.JoinHostPort`.
- [Logging And GoDoc](reference/logging-and-godoc.md) — Injected `log/slog` loggers,
  `slog.Attr` allocation discipline, `slog.LogValuer` redaction, GoDoc comments, and
  runnable `Example*` tests.
- [Testing Best Practices](reference/testing-best-practices.md) — Code-level unit test
  craft: table-driven `t.Run` subtests, `t.Helper()`, `t.Cleanup()`, `t.TempDir()`,
  `t.Context()`, `t.Parallel()` isolation, `go-cmp`, and verified handwritten fakes.
- [Anti-LLM-Slop Patterns](reference/anti-llm-slop-patterns.md) — Contrastive catalog of
  20 recurring LLM Go failure modes (including Cobra global `var rootCmd`/`init()` flag
  registration) to reject during authoring and review.

## Cloud-Native And Systems Style Delta

- [Cloud-Native And Systems Style](reference/cloud-native-and-systems-style.md) —
  `net/netip` value types over `net.IP`, `sync.Pool` misuse guards and reset-before-put,
  `#cgo noescape`/`nocallback` boundary idioms, and Kubernetes `Reconcile` idempotency
  and structured logging conventions.
