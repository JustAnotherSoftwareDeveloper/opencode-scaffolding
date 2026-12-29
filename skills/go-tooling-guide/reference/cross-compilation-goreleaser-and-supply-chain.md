# Cross-Compilation, GoReleaser, And Supply Chain

Ship zero-dependency static Go binaries across operating systems and CPU architectures
with reproducible flags, dead-code-elimination hygiene, `GoReleaser` v2 distribution
channels, and verifiable software supply-chain attestations.

## Static Cross-Compilation Flags

Build portable static binaries with explicit target variables and stripping flags:

```sh
CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build \
  -trimpath \
  -ldflags="-s -w -X main.version=${VERSION} -X main.commit=${COMMIT} -X main.date=${DATE}" \
  -o ./dist/app ./cmd/app
```

- **`CGO_ENABLED=0`:** Eliminates runtime `glibc`/`musl` dynamic-linker dependencies so
  the binary runs identically on `scratch`, `distroless`, Alpine, and Debian hosts. Keep
  `CGO_ENABLED=1` only when linking a C library genuinely requires `cgo`; in that case
  cross-compile using a C cross-toolchain (such as `zig cc`) or native OS runners
  rather than silently disabling `cgo`.
- **`-trimpath`:** Removes local filesystem paths from compiled binary metadata and
  stack frames, enabling bit-for-bit reproducibility across machines.
- **`-ldflags="-s -w"`:** Strips symbol tables and DWARF debug info (~25%–30% smaller
  binaries) while keeping Go's `gopclntab` intact so panic stack traces remain readable.
- **CPU microarchitecture flags:** Leave `GOAMD64` and `GOARM64` at default baselines
  for broad public distribution; raise them (`GOAMD64=v3`) only for homogeneous fleet
  deployments.

## Linker Dead-Code Elimination Traps

Go's linker eliminates unreachable methods automatically unless reflection forces broad
method retention:

- **The `text/template` and `html/template` trap:** Importing `text/template` or
  `html/template` (directly or transitively) references `reflect.Value.MethodByName`,
  which forces the linker to retain all exported methods on reachable types and can
  inflate single binaries by several megabytes.
- **Auditing binary bloat:** Inspect symbol sizes with `go tool nm -size ./dist/app` or
  trace why a package was linked via `go build -ldflags="-dumpdep" ./cmd/app`.
- **CLI framework DCE tags:** When using `urfave/cli`, pass
  `-tags=urfave_cli_no_template,urfave_cli_no_completion` if custom templates or built-in
  completions are unused to preserve linker dead-code elimination.

## GoReleaser V2 Release Configuration

Standardize multi-platform CLI and daemon releases on **`GoReleaser` v2**
(`.goreleaser.yaml` with `version: 2`):

```yaml
version: 2

builds:
  - id: app
    main: ./cmd/app
    binary: app
    env:
      - CGO_ENABLED=0
    flags:
      - -trimpath
    ldflags:
      - -s -w -X main.version={{.Version}} -X main.commit={{.Commit}} -X main.date={{.Date}}
    goos: [linux, darwin, windows]
    goarch: [amd64, arm64]
    mod_timestamp: "{{ .CommitTimestamp }}"

archives:
  - formats: [tar.gz]
    format_overrides:
      - goos: windows
        formats: [zip]

checksum:
  name_template: checksums.txt

sboms:
  - artifacts: archive

signs:
  - cmd: cosign
    signature: "${artifact}.sigstore.json"
    args:
      - sign-blob
      - "--bundle=${signature}"
      - "${artifact}"
      - "--yes"
    artifacts: checksum
```

- **Package managers and native packages:** Extend `.goreleaser.yaml` as needed with
  `nfpms` (`.deb`, `.rpm`, `.apk` bundling `systemd` units and shell completions),
  `brews` / `homebrew_casks` (Homebrew), `winget`, `scoop`, `krew` (`kubectl` plugins),
  and `kos` (`ko` multi-arch OCI images synced to the same release tag).

## Supply-Chain Signing, SBOMs, And SLSA

- **SBOMs:** Generate SPDX or CycloneDX SBOMs via GoReleaser's `sboms:` block (Syft) so
  every release archive and container image carries a machine-readable dependency graph.
- **Cosign v3 keyless signing:** Prefer keyless OIDC signing with Cosign v3 bundle
  output (`--bundle=${signature}`) in CI (`id-token: write`) over managing long-lived
  private signing keys. Pair `signs:` (for checksums/archives) with `docker_signs:` (for
  OCI image digests).
- **SLSA Level 3 provenance:** Emit non-falsifiable build provenance using GitHub
  Artifact Attestations (`actions/attest-build-provenance`) or the SLSA Go builder
  (`slsa-framework/slsa-github-generator`) so downstream consumers can verify artifact
  origin from tag to source commit.

## Local Dry-Runs And Release Authorization

- Validate release configuration safely on pull requests and local checkouts:

```sh
goreleaser check
goreleaser release --snapshot --clean
```

- Never push release git tags, run live `goreleaser release`, or publish Homebrew,
  Winget, Scoop, Krew, or container artifacts without explicit release authorization.
