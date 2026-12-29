---
name: go-testing-guide
description: "Use as passive guidance for Go 1.24–1.27 test suite architecture across Enterprise and Cloud-Native Go: test layers, -race and testing/synctest, b.Loop() benchmarks and fuzzing, fixtures and golden files, coverage and CI gates, chi/ConnectRPC/testcontainers-go/Cobra testing, stdlib testing with envtest and kind (plus Ginkgo/Gomega brownfield parity), network chaos and TLS testing, and goleak/goroutineleak/FlightRecorder verification."
selection:
  role: reference
  tags:
    actions: [architect Go tests, design concurrency tests, write Go benchmarks, write Go fuzz tests, configure testcontainers-go, configure envtest, test Go CLI, verify goroutine leaks]
    inputs: [Go test suite, integration test requirements, Kubernetes operator test suite, benchmark or fuzz target, coverage config]
    outputs: [Go test suite architecture guidance]
    topics: [Go testing, race detector, testing/synctest, b.Loop, benchstat, testing.F fuzzing, golden files, coverage, testcontainers-go, envtest, kind, Ginkgo, Gomega, net.Pipe, mTLS testing, goleak, goroutineleak, FlightRecorder]
    environments: [Go service, Go CLI, Go library, Kubernetes operator, Go network daemon]
    constraints: [passive reference, Go-only scope, preserve existing suite conventions unless migrating]
  use_when:
    - "architecting Go test suites, -race or testing/synctest tests, b.Loop() benchmarks, fuzzing, or coverage gates"
    - "designing chi/ConnectRPC/testcontainers-go/Cobra tests, envtest/kind operator tests, network chaos/TLS, or leak checks"
  not_for:
    - "code-level table-driven test style, t.Helper(), t.Cleanup(), or handwritten fake idioms (use go-style-guide)"
    - "go.mod tools, golangci-lint v2, go vet, govulncheck, CI YAML, GoReleaser, Dockerfiles, or ko (use go-tooling-guide)"
    - "Enterprise Go service, CLI, HTTP/RPC, SQL, worker, or library architecture (use go-enterprise-architecture-guide)"
    - "Kubernetes operator/CRD, network daemon, TLS, or runtime/GC architecture (use go-cloud-native-architecture-guide)"
    - "TinyGo firmware, Go browser/Wasm frontends, or C/Rust eBPF kernel programs beyond Go's cgo/eBPF boundary"
    - "OpenCode repository scripts under scripts/ (use skill-script-python-writer or skill-script-node-writer)"
  supports: [enterprise-go-writer, cloud-native-go-writer]
class: documentation
---

# Go Testing Guide

Passive architectural reference for building fast, deterministic, race-free **Go 1.24–1.27**
test suites across **Enterprise Go** and **Cloud-Native Go**.

## Defaults, Precedence, And Cross-Skill Boundaries

Preserve an existing repository's test harness (`Ginkgo`/`Gomega`, `testify`, custom
container scripts) and Go version floor unless migration is explicitly requested. For
greenfield work, apply these locked defaults:

- **Core test stack:** Stdlib `testing` with mandatory `-race`, Go 1.25+/1.27+
  `testing/synctest` (plus `synctest.Sleep` and `httptest.NewTestServer` in-memory
  networking), and Go 1.24+ `b.Loop()` benchmarks paired with native `testing.F`
  fuzzing.
- **Enterprise integration:** `httptest` for `chi/v5` and `connectrpc.com/connect/v2`,
  `testcontainers-go` for real PostgreSQL/broker verification, and constructor-injected
  Cobra (`v1.10+`) I/O and golden-file testing.
- **Cloud-native verification:** Stdlib `testing` + `sigs.k8s.io/controller-runtime/pkg/envtest`
  and `kind` end-to-end clusters (with full **`Ginkgo`/`Gomega` brownfield parity** for
  existing Kubebuilder scaffolds), plus `goleak` `v1.3+`, `goroutineleak`, and
  `runtime/trace.FlightRecorder`.
- **Code-level test craft:** Load `go-style-guide` and consult
  `go-style-guide -> reference/testing-best-practices.md` for table-driven `t.Run`
  structure, `t.Helper()`, `t.Cleanup()`, `t.Context()`, `go-cmp`, and handwritten fake
  idioms.
- **CI runner and lint wiring:** Load `go-tooling-guide` and consult
  `go-tooling-guide -> reference/dependency-governance-and-ci.md` for GitHub Actions
  workflows, module caching, `golangci-lint` v2, and `govulncheck` sequencing.

## Shared Core References

- [Test Architecture And Layers](reference/test-architecture-and-layers.md) —
  Unit, integration, and e2e test tiers, `-short` vs. build tags, black-box
  `_test` packages, `go-cmp` / `testify` posture, verified fakes, and `TestMain` hygiene.
- [Concurrency And Synctest](reference/concurrency-and-synctest.md) —
  Mandatory `-race` discipline, Go 1.25+ `testing/synctest` bubbles and durable
  blocking rules, Go 1.27+ `synctest.Sleep`, and `httptest.NewTestServer` in-memory
  networking.
- [Benchmarks, Fuzzing, And Profiling](reference/benchmarks-fuzzing-and-profiling.md) —
  Go 1.24+ `b.Loop()`, `-benchmem` and `benchstat` statistical comparisons, allocation
  assertions, native `testing.F` fuzzing, and benchmark profiling.
- [Fixtures, Golden Files, And Isolation](reference/fixtures-golden-files-and-isolation.md) —
  `testdata/` layout, `-update` golden-file discipline, `t.TempDir()` / `os.Root`,
  deterministic seeds and clocks, and `-shuffle=on` isolation checks.
- [Coverage And CI Gates](reference/coverage-and-ci-gates.md) —
  `-coverprofile`, `-covermode=atomic`, `-coverpkg`, `go build -cover` + `covdata`
  integration binary coverage, `go test -json`, timeouts, and CI sharding.

## Enterprise Integration References

- [Enterprise HTTP, RPC, DB, And CLI Testing](reference/enterprise-http-rpc-db-and-cli-testing.md) —
  `chi/v5` and `ConnectRPC` v2 in-process tests, `testcontainers-go` PostgreSQL +
  `goose` migration suites (with `PARTIAL` reporting when Docker is absent), and
  constructor-injected Cobra CLI I/O, exit-code, and golden tests.

## Cloud-Native And Runtime Verification References

- [Cloud-Native Envtest And Kind](reference/cloud-native-envtest-and-kind.md) —
  Stdlib `testing` + `envtest` greenfield default, air-gapped `setup-envtest -i`
  caching, `OwnerReference` GC and non-reclaiming namespace gotchas, `kind` e2e
  clusters, and `Ginkgo`/`Gomega` brownfield parity.
- [Network Chaos And TLS Testing](reference/network-chaos-and-tls-testing.md) —
  `net.Pipe()` protocol harnesses, custom `net.Conn` fault injection (partial writes,
  stalls, half-close, resets), ephemeral in-memory mTLS PKI, cert rotation, and
  zero-downtime reload tests.
- [Runtime Profiling And Leak Testing](reference/runtime-profiling-and-leak-testing.md) —
  `go.uber.org/goleak` `v1.3+` (`IgnoreAnyFunction`, `testing.runFuzzing` caveat),
  Go 1.26+/1.27+ `goroutineleak` profile checks, Go 1.25+ `FlightRecorder` failure
  snapshots, and `GOMEMLIMIT` memory-ceiling stress tests.
