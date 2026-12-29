# Dependency Governance And CI

Keep Go dependency graphs small, cryptographically verified, and continuously gated by
fast, reproducible CI pipelines.

## Stdlib-First Dependency Selection Rubric

Go's standard library covers the majority of utility needs natively. Before adding a
third-party module, verify that modern Go (`Go 1.24+`) does not already provide the
capability:

- **Collections, iteration, and strings:** Prefer `slices`, `maps`, `cmp`, `iter`, and
  `strings.Cut` over generic utility packages.
- **Structured logging and errors:** Prefer `log/slog` and `errors.Join` / `fmt.Errorf`
  wrapping over legacy logging or error-wrapping wrappers (unless a brownfield codebase
  standardizes on `zap` or `zerolog`).
- **Networking, filesystem, and JSON:** Prefer `net/netip` over `net.IP` helpers,
  `os.Root` (Go 1.24+) for path-confined filesystem access, `sync/atomic` typed
  wrappers over legacy third-party atomic packages, and `encoding/json/v2` (Go 1.27+)
  for greenfield strict JSON encoding/decoding.
- **Testing concurrency:** Prefer `testing/synctest` (Go 1.25+) over hand-rolled
  sleep/retry harnesses.
- **Single-purpose vetting:** When adding a third-party dependency, inspect its
  transitive tree (`go mod graph`, `go list -m all`), license, active maintenance, and
  whether a smaller stdlib-compatible library (for example, `chi/v5` or `koanf/v2`)
  avoids pulling an entire framework ecosystem.

## Checksum Verification And Build Metadata

- **Always commit `go.sum`:** Never gitignore `go.sum`—even for libraries—so the Go
  Checksum Database (`sum.golang.org`) detects tampered module versions across every
  developer and CI runner.
- **Verify cached modules:** Run `go mod verify` in security-sensitive builds to confirm
  downloaded modules match `go.sum` hashes.
- **Keep library `go.mod` free of `replace`:** `replace` directives are ignored when a
  module is consumed as a dependency; avoid relying on them in published modules.
- **Inspect embedded dependency SBOMs:** Go embeds exact module paths, versions, and
  compiler flags into compiled binaries. Audit any shipped binary with:

```sh
go version -m -json ./bin/app
```

- **Vendoring policy:** Omit `vendor/` by default and rely on the module proxy and CI
  cache. Commit `vendor/` (and build with `-mod=vendor`) only when an explicit
  air-gapped or hermetic build policy requires offline compilation without a proxy
  mirror.

## Ordered GitHub Actions CI Pipeline

Pin the CI Go version directly from `go.mod` so local and CI toolchains stay aligned,
and order checks from fastest feedback to heaviest verification:

```yaml
jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v5
        with:
          go-version-file: go.mod
          cache: true
      - name: Module tidiness
        run: go mod tidy -diff
      - name: Vet
        run: go vet ./...
      - name: Lint
        id: lint
        uses: golangci/golangci-lint-action@v7
        with:
          version: v2.x
          args: --timeout=5m
      - name: Format diff check
        if: ${{ !cancelled() && steps.lint.outcome != 'skipped' }}
        run: golangci-lint fmt --diff
      - name: Vulnerability reachability
        run: go tool govulncheck ./...
      - name: Race-enabled tests
        run: go test -race -count=1 ./...
```

- **Sequence CI gates cleanly:**
  1. Fast hygiene (`go mod tidy -diff`, generated-code drift check).
  2. Static correctness, formatting, and security (`go vet ./...`, `golangci-lint run`,
     `golangci-lint fmt --diff` immediately after `golangci-lint-action` to reuse its
     cached binary even when lint reports findings, and `govulncheck ./...`).
  3. Race-enabled tests (`go test -race -count=1 ./...`; load `go-testing-guide` and
     see `go-testing-guide -> reference/coverage-and-ci-gates.md` for test layering,
     coverage thresholds, and sharding).
  4. Packaging dry-runs (`CGO_ENABLED=0 go build ./...`, `goreleaser check`, or
     `ko build --local`).
- **Avoid cached test false-passes in release gates:** Pass `-count=1` in CI when tests
  depend on external fixtures or environment state; omit `-count=1` during local
  iteration to preserve Go's test cache.
- **Avoid running `golangci-lint` via `go get -tool`:** Prefer the official
  `golangci-lint` binary or `golangci-lint-action` rather than adding `golangci-lint`
  to `go.mod` `tool` directives—its massive dependency graph bloats `go.mod` and
  `go.sum` severely.
