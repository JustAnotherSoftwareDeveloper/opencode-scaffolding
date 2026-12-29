# Cloud-Native Go Workflow Routes

Cohesive vertical slice blueprints for **Cloud-Native and Systems Go** projects
defaulting to **Go 1.27+, Kubebuilder v4, `sigs.k8s.io/controller-runtime` and
`k8s.io/client-go` in 1:1 minor-version lockstep, CEL CRD validation ahead of webhooks,
stdlib `testing` + `envtest` (with `Ginkgo`/`Gomega` brownfield parity), `ko`/distroless/
SLSA multi-arch packaging, hardened OS/TLS daemon lifecycles, and Go 1.25–1.27 runtime
controls (cgroup `GOMAXPROCS`, `GOMEMLIMIT`, Green Tea GC, `FlightRecorder`,
`goroutineleak`)**. Every slice assigns **`cloud-native-go-writer`** plus strictly
**1–2 passive documentation guides**.

## 1. Scaffolding A Kubernetes Operator And Controller (Kubebuilder v4)

1. **Slice 1 — Kubebuilder v4 Scaffold, Dependency Lockstep, And Quality Gates:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-tooling-guide`,
     `go-cloud-native-architecture-guide`
   - **Scope:** Initialize Kubebuilder v4 layout, lock `controller-runtime` and
     `k8s.io/*` minor tracks 1:1, configure `go.mod` `tool` directives (`controller-gen`,
     `setup-envtest`) and `golangci-lint` v2, and verify `make manifests generate` drift.
   - **Verification:** `make manifests generate` (clean diff), `golangci-lint run`,
     `go vet ./...`, and `govulncheck ./...` exit 0.
2. **Slice 2 — Level-Based Idempotent Reconciler, Status Subresource, And Finalizers:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-cloud-native-architecture-guide`,
     `go-style-guide`
   - **Scope:** Implement `Reconcile` loop, `OwnerReference` ownership, status conditions,
     finalizers, event predicates, leader election config, and least-privilege RBAC
     markers.
3. **Slice 3 — Stdlib `testing` + `envtest` Reconciliation Suite:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-testing-guide`,
     `go-cloud-native-architecture-guide`
   - **Scope:** Add `envtest` reconciliation tests with unique namespaces per test
     (honoring `envtest` `OwnerReference` GC limits); report `PARTIAL` if `setup-envtest`
     assets are absent.

## 2. CRD Versioning, CEL Validation, And Webhooks

1. **Slice 1 — CRD API Types, CEL Validation, And Manifest Generation:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-cloud-native-architecture-guide`,
     `go-tooling-guide`
   - **Scope:** Define versioned Go API types (`v1alpha1`/`v1beta1`/`v1`), Kubebuilder
     CEL `x-kubernetes-validations` rules, storage-version markers, and clean
     `make manifests generate` output.
2. **Slice 2 — Hub-And-Spoke Conversion And Admission Webhooks:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-cloud-native-architecture-guide`,
     `go-style-guide`
   - **Scope:** Implement lossless hub-and-spoke conversion webhooks and defaulting/
     validating admission webhooks (only where CEL cannot express the invariant) with
     explicit `failurePolicy` and cert-rotation wiring.
3. **Slice 3 — Conversion Round-Trip And `envtest` Admission Verification:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-testing-guide`,
     `go-cloud-native-architecture-guide`
   - **Scope:** Fuzz/round-trip conversion tests plus `envtest` webhook admission tests
     (`PARTIAL` if `setup-envtest` assets are unavailable).

## 3. Building A Network Daemon Or Reverse Proxy

1. **Slice 1 — `ReverseProxy`, `net/netip` Routing, `http.Protocols`, And Backpressure:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-cloud-native-architecture-guide`,
     `go-style-guide`
   - **Scope:** Implement `httputil.ReverseProxy` (`Rewrite`, hop-by-hop hygiene, tuned
     `http.Transport` pools), `net/netip` ACL/routing value types, HTTP/1.1/H2/h2c via
     `http.Protocols`, bounded concurrency, and explicit server/upstream timeouts.
2. **Slice 2 — `net.Pipe()` Fault Injection, `testing/synctest`, And Leak Verification:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-testing-guide`,
     `go-cloud-native-architecture-guide`
   - **Scope:** Verify partial writes, upstream stalls, half-close/reset faults,
     `go test -race`, `testing/synctest` timeouts, and `goleak`/`goroutineleak` checks.

## 4. Configuring TLS, mTLS, And ACME Rotation

1. **Slice 1 — Hardened TLS 1.3, Hot Cert Rotation, And mTLS/ACME/SPIFFE Integration:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-cloud-native-architecture-guide`,
     `go-style-guide`
   - **Scope:** Configure TLS 1.3 minimum posture, lock-free `GetCertificate` /
     `GetConfigForClient` rotation, `VerifyPeerCertificate` mTLS authorization, and
     ACME/`cert-manager`/SPIFFE workload-identity integration.
2. **Slice 2 — Ephemeral PKI, Rotation, And Handshake Fault Verification:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-testing-guide`,
     `go-cloud-native-architecture-guide`
   - **Scope:** Exercise live certificate swaps, expired/revoked peer rejection, and
     handshake deadlines using ephemeral in-memory PKI with `-race`.

## 5. Building An OS Daemon And `systemd` Lifecycle

1. **Slice 1 — `systemd` `sd_notify`, Socket Activation, And Zero-Downtime Reloads:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-cloud-native-architecture-guide`,
     `go-style-guide`
   - **Scope:** Wire `sd_notify` readiness/watchdog notifications, inherited socket
     activation or Unix domain sockets/`SO_REUSEPORT`, `SIGHUP` atomic config reload,
     `SIGTERM`/`SIGINT` connection drain, and privilege-dropping boundaries.
2. **Slice 2 — Reload, Signal-Drain, And Goroutine-Leak Verification:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-testing-guide`, `go-style-guide`
   - **Scope:** Validate atomic config reload under in-flight load, deterministic
     shutdown deadlines via `testing/synctest`, and zero leaked goroutines.

## 6. Container Runtime, GC, `pprof`, And Zero-Alloc Tuning

1. **Slice 1 — Baseline Benchmarks, `pprof`/`FlightRecorder`, And Leak Capture:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-testing-guide`,
     `go-cloud-native-architecture-guide`
   - **Scope:** Establish repeatable `b.Loop()` `-benchmem` baselines, loopback-only
     `pprof`, `runtime/trace.FlightRecorder` tail-latency snapshots, and `goroutineleak`
     diagnostics before editing hot paths.
2. **Slice 2 — Allocation Reduction, Pointer-Free Refactors, And Runtime Controls:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-cloud-native-architecture-guide`,
     `go-style-guide`
   - **Scope:** Apply escape-analysis (`-gcflags=-m`) fixes, pointer-free structs/compact
     byte slices, reset-before-put `sync.Pool` guards, cgroup-aware `GOMAXPROCS` cleanup,
     and `GOMEMLIMIT`/`GOGC` sizing.
3. **Slice 3 — `benchstat` Regression Gate And `GOMEMLIMIT` Stress Verification:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-testing-guide`,
     `go-cloud-native-architecture-guide`
   - **Scope:** Prove statistically significant allocation/latency improvement via
     `benchstat` and bounded memory behavior under `GOMEMLIMIT` stress tests.

## 7. Building A Host Agent Or `cgo`/`cilium/ebpf` Go Control Plane

1. **Slice 1 — `bpf2go` Tool Directive And Codegen Drift Gate (when using `cilium/ebpf`):**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-tooling-guide`,
     `go-cloud-native-architecture-guide`
   - **Scope:** Register `github.com/cilium/ebpf/cmd/bpf2go` via `go.mod` `tool`, wire
     `//go:generate go tool bpf2go` against existing compiled/authored eBPF objects
     (excluding C/Rust kernel-program authoring), and verify clean codegen diff.
2. **Slice 2 — Confined Host Agent, eBPF Loader/Map Control Plane, Or Isolated `cgo`:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-cloud-native-architecture-guide`,
     `go-style-guide`
   - **Scope:** Confine procfs/sysfs/host reads with `os.Root`, manage `cilium/ebpf`
     collection/map/ringbuf lifecycles, or isolate `cgo` boundaries with
     `#cgo noescape`/`nocallback` and strict pointer rules.
3. **Slice 3 — Control-Plane Unit, Leak, And Host-Boundary Verification:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-testing-guide`, `go-style-guide`
   - **Scope:** Test collector/agent logic, ringbuf decoding, and goroutine cleanup with
     `-race`; report `PARTIAL` when privileged kernel/eBPF execution is unavailable.

## 8. Expanding `envtest` And `kind` Verification Suites

1. **Slice 1 — Air-Gapped `setup-envtest` Harness And Suite Foundation:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-testing-guide`, `go-tooling-guide`
   - **Scope:** Configure `setup-envtest` (`KUBEBUILDER_ASSETS`, offline `-i` caching) and
     stdlib `testing` harness (preserving `Ginkgo`/`Gomega` in brownfield operators).
2. **Slice 2 — Reconciliation Edge Cases, `kind` E2E Cluster Suite, And Leak Checks:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-testing-guide`,
     `go-cloud-native-architecture-guide`
   - **Scope:** Verify requeue backoff, informer cache lag, finalizer deletion, `kind`
     end-to-end convergence, and `goleak`/`goroutineleak` checks (`PARTIAL` when `envtest`
     or `kind`/Docker cannot run).

## 9. Packaging With `ko`, Distroless, Kustomize, And SLSA

1. **Slice 1 — Multi-Arch OCI Images, `PodSecurity` `restricted`, And Operator Bundles:**
   - **Owner + Guides:** `cloud-native-go-writer` + `go-tooling-guide`,
     `go-cloud-native-architecture-guide`
   - **Scope:** Configure `.ko.yaml` or multi-stage distroless/scratch `Dockerfile`
     (`linux/amd64`, `linux/arm64`), non-root read-only `PodSecurity` `restricted`
     manifests, Kustomize/Helm overlays, and SBOM/Cosign/SLSA checks verified via
     `ko build --local` and `kustomize build`. Require explicit release authorization
     before live cluster apply (`kubectl apply`/`helm upgrade`) or registry push.
