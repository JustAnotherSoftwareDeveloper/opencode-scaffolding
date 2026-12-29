# Cloud-Native Packaging And Ko

Design production Kubernetes deployment topologies, PodSecurity `restricted` runtime
postures, immutable digest rollouts, and admission-time supply-chain verification for
Go operators, DaemonSets, and network daemons.

This reference owns **architectural deployment topology and cluster runtime posture**.
Delegate build commands, templates, and packaging workflows explicitly to
`go-tooling-guide`:

- Multi-stage static Dockerfiles, `distroless`/`scratch` image selection, and `ko`
  build commands: `go-tooling-guide -> reference/containers-distroless-and-ko.md`.
- Static cross-compilation flags, `GoReleaser` v2, SBOM generation, Cosign v3 signing,
  and SLSA provenance pipelines:
  `go-tooling-guide -> reference/cross-compilation-goreleaser-and-supply-chain.md`.
- Kubebuilder `Makefile` targets, Kustomize overlay validation, `dist/install.yaml`,
  Helm CRD upgrade caveats, and OLM bundles:
  `go-tooling-guide -> reference/k8s-manifests-and-operator-packaging.md`.

## Workload Deployment Topologies

Match the Kubernetes workload controller and lifecycle settings to the Go component's
failure domain:

- **Kubernetes operators (`Deployment`, active-passive HA):** Run `2` replicas with
  `controller-runtime` leader election enabled, `podAntiAffinity` across nodes/zones,
  and a `PodDisruptionBudget` (`minAvailable: 1`) so node drains trigger fast Lease
  failover rather than reconciliation outages. Separate `/healthz` (liveness: ping
  only, never fail on transient API server blips) from `/readyz` (readiness: informer
  cache synced and webhook cert loaded).
- **Network proxies and gateways (`Deployment` or `DaemonSet`, active-active):** Pair
  a `PodDisruptionBudget` with a `preStop` sleep (typically `5s`–`10s`, allowing
  EndpointSlice/kube-proxy/load-balancer deregistration to propagate before closing the
  listener) and set `terminationGracePeriodSeconds` strictly greater than
  `preStop + graceful drain timeout`.
- **Host and node agents (`DaemonSet`):** Assign an explicit `PriorityClassName` (such
  as `system-node-critical` only for essential networking/telemetry agents) and narrow
  `tolerations`. Avoid `hostNetwork: true` and `hostPID: true` unless the agent
  genuinely inspects host namespaces or manages node network interfaces; bind metrics
  or admin endpoints to pod IP or loopback rather than `0.0.0.0` on the host network.

## PodSecurity `restricted` And Runtime Constraints

Design pure-Go operators and proxies to run cleanly under the Kubernetes PodSecurity
**`restricted`** standard by default:

- **Mandatory container security context:** Set `runAsNonRoot: true`, numeric
  `runAsUser` / `runAsGroup` (matching `65532` for `distroless:nonroot`),
  `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true`,
  `capabilities.drop: ["ALL"]`, and `seccompProfile.type: RuntimeDefault`.
- **Narrow capability exceptions for edge/host daemons:** Only add the minimal Linux
  capability actually required (for example, `NET_BIND_SERVICE` only if binding `<1024`
  without socket activation or Service port remapping, or `BPF` + `PERFMON` for an eBPF
  node agent). Never fall back to `privileged: true` to work around a missing
  capability or writable mount.
- **Writable scratch paths:** With `readOnlyRootFilesystem: true`, mount an explicit
  size-bounded `emptyDir` (`sizeLimit`) for `/tmp` (for example, temporary
  `FlightRecorder` snapshots or atomic file renames) and never write state inside the
  container image layer.

## Distroless And Scratch Runtime Operational Constraints

Minimal static images shrink CVE attack surface dramatically, but impose concrete
runtime architecture requirements that must be designed in upfront:

- **No shell or debugging binaries in production containers:** Health checks must use
  native HTTP (`httpGet`) or gRPC probes—never `exec` probes calling `curl`, `wget`, or
  `sh`. Use ephemeral debug containers (`kubectl debug --target=...`) when live
  cluster diagnostics are needed, paired with loopback `pprof` endpoints.
- **CA certificates and timezone data:** Ensure outbound TLS clients and timezone
  conversions work without OS packages—rely on `distroless/static` CA/tzdata assets, or
  embed `_ "time/tzdata"` and explicitly copy `/etc/ssl/certs/ca-certificates.crt` when
  running on `scratch`.
- **No dynamic linker (`CGO_ENABLED=0`):** Pure-Go workloads avoid `glibc` version
  mismatches across distros; if a component genuinely requires `cgo`, document the
  glibc/musl base-image requirement explicitly as an architectural exception.

## Immutable Digests, Multi-Arch Rollouts, And Admission Verification

- **Pin deployed manifests by immutable digest (`@sha256:...`):** Reference container
  images by content-addressable OCI digest (`registry.example.com/org/op@sha256:...`)
  in production Kustomize/Helm/GitOps manifests rather than floating tags (`:latest` or
  mutable `:v1`) so rollbacks and multi-cluster rollouts execute identical binaries.
- **Ship multi-arch OCI manifest lists (`linux/amd64` + `linux/arm64`):** Heterogeneous
  cloud clusters mix x86 and Graviton/Arm64 node pools. Publish a single OCI image
  index referencing both architectures so node scheduling works transparently without
  arch-specific tags.
- **Enforce supply-chain attestations at cluster admission:** Close the loop between
  CI signing (`GoReleaser`/`ko` + Cosign v3 + SPDX/CycloneDX SBOMs + SLSA provenance)
  and runtime trust by enforcing image signature and provenance verification in cluster
  admission policy engines (such as Kyverno `verifyImages` or Sigstore Policy
  Controller) pinned to the repository's expected OIDC issuer and workflow identity.
- **Keep RBAC minimal per deployment environment:** Pair immutable images with
  least-privilege `ServiceAccount` tokens (`automountServiceAccountToken: false` on
  proxies/daemons that never call the Kubernetes API, and tightly scoped `Role` /
  `ClusterRole` bindings on operators).
