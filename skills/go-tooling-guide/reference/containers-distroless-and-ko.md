# Containers, Distroless, And Ko

Package Go services, daemons, and controllers into minimal, non-root, multi-architecture
OCI images using either multi-stage static Dockerfiles or daemonless `ko` builds.

## Choosing Between `ko` And Multi-Stage Dockerfiles

- **Choose `ko` for pure-Go workloads:** Services, Kubernetes operators, and containerized
  CLIs that compile cleanly with `CGO_ENABLED=0` and need no OS packages or non-Go
  runtime binaries benefit from `ko`'s zero-Dockerfile, daemonless multi-arch builds,
  automatic SPDX SBOM attachment, and fast incremental layering.
- **Choose a multi-stage `Dockerfile` when non-Go assets exist:** Use Docker/BuildKit
  when bundling `cgo`/C shared libraries, static web assets built by another toolchain,
  or required OS utilities.

## Multi-Stage Static Dockerfile Pattern

Use BuildKit's `BUILDPLATFORM`, `TARGETOS`, and `TARGETARCH` arguments so the Go
compiler cross-compiles natively on the build host instead of running slow QEMU
emulation inside the builder stage:

```dockerfile
# syntax=docker/dockerfile:1
FROM --platform=$BUILDPLATFORM golang:1.27-bookworm AS builder
WORKDIR /src

COPY go.mod go.sum ./
RUN --mount=type=cache,target=/go/pkg/mod \
    go mod download

COPY . .
ARG TARGETOS TARGETARCH
RUN --mount=type=cache,target=/go/pkg/mod \
    --mount=type=cache,target=/root/.cache/go-build \
    CGO_ENABLED=0 GOOS=$TARGETOS GOARCH=$TARGETARCH \
    go build -trimpath -ldflags="-s -w" -o /out/app ./cmd/app

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=builder /out/app /app
USER nonroot:nonroot
ENTRYPOINT ["/app"]
```

- **Base image selection:**
  - `gcr.io/distroless/static-debian12:nonroot` — default for `CGO_ENABLED=0` binaries;
    ships CA certificates, `/etc/passwd` (`nonroot` UID `65532`), and tzdata with no
    shell or package manager.
  - `scratch` — smallest possible image; requires explicitly copying
    `/etc/ssl/certs/ca-certificates.crt` from the builder, importing `_ "time/tzdata"`
    (or copying `/usr/share/zoneinfo`), and setting a numeric `USER 65532:65532`.
  - `gcr.io/distroless/base-debian12:nonroot` — use only when `cgo`/glibc is required.
- **Pin base images by digest in production:** Replace floating tags with `@sha256:...`
  digests managed by Renovate or Dependabot for reproducible builds.
- **Multi-arch BuildKit build:** Run
  `docker buildx build --platform linux/amd64,linux/arm64 -t myrepo/app:dev .` (omit
  `--push` during local verification).

## Daemonless OCI Builds With `ko`

`ko` builds Go import paths directly into OCI images without a Docker daemon or
Dockerfile, defaulting to a static non-root distroless base image and reproducible
timestamps.

```yaml
# .ko.yaml
defaultBaseImage: gcr.io/distroless/static-debian12:nonroot
builds:
  - id: app
    main: ./cmd/app
    env:
      - CGO_ENABLED=0
    flags:
      - -trimpath
    ldflags:
      - -s -w
```

```sh
# Local verification without pushing to a remote registry
ko build --local --platform=linux/amd64 ./cmd/app

# Load directly into a local kind cluster
KO_DOCKER_REPO=kind.local ko build ./cmd/app

# Multi-arch build and publish (only when registry push is authorized)
ko build --platform=linux/amd64,linux/arm64 ./cmd/app
```

- **SBOM and attestation synergy:** `ko` generates SPDX SBOMs automatically by default
  (configurable via `--sbom=spdx`) and integrates directly with `GoReleaser` v2 (`kos:`)
  and `kubectl`/`kustomize` workflows via `ko resolve -f config/`.

## Container Build Hygiene Checks

- Confirm binaries run under a read-only root filesystem (write temporary files only to
  mounted `/tmp` or explicit writable volumes).
- Scan the compiled release binary (locally via `go tool govulncheck -mode=binary ./bin/app`
  or inside the builder stage against `/out/app` before assembling the final runtime
  image) to catch reachable stdlib or dependency CVEs embedded in the image.
- Never execute `docker push`, `docker buildx build --push`, or remote `ko build` pushes
  unless registry publication is explicitly authorized.
