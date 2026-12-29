# Vet, Modernizers, And Vulncheck

Pair Go's first-party correctness and modernization tools (`go vet`, Go 1.26+ `go fix`)
with standalone `govulncheck` reachability analysis. Each serves a distinct role that
`golangci-lint` does not replace.

## First-Party `go vet` Analyzers

Run `go vet ./...` as an unconditional fast gate in local development and CI. Even when
`golangci-lint` runs `govet`, invoking `go vet` directly guarantees zero config drift
and catches correctness bugs tied to the installed Go toolchain version:

- **High-signal built-in analyzers:** `printf` (format verbs), `copylocks` (copied
  mutexes/WaitGroups), `lostcancel` (leaked `context.CancelFunc`), `waitgroup` (calling
  `wg.Add` inside the spawned goroutine), `hostport` (unsafe `fmt.Sprintf("%s:%d")`
  breaking IPv6 literals instead of `net.JoinHostPort`), `slog` (malformed key-value
  pairs), and `stdversion` (calling stdlib symbols newer than `go.mod`'s declared `go`
  floor).
- **Testing vet flag:** `go test` runs a fast subset of vet analyzers automatically,
  but it does not run the full `go vet ./...` suite—always invoke `go vet ./...`
  explicitly.

## Go 1.26+ `go fix` Modernizers

Go 1.26+ rebuilt `go fix` on the `golang.org/x/tools/go/analysis` framework with
built-in modernizers that safely upgrade code to idiomatic features permitted by the
module's `go.mod` `go` version.

```sh
# Preview modernizations without modifying files
go fix -diff ./...

# Apply safe modernizations across the module
go fix ./...
```

- **What `go fix` modernizes:** Automatically rewrites older idioms to newer Go
  primitives allowed by `go.mod` (such as `interface{}` to `any`, manual loops to
  `slices`/`maps` helpers or `for i := range n`, `min`/`max`, `strings.Cut`, `wg.Go`,
  `t.Context()`, and `new(expr)` pointer helpers).
- **Library-authored `//go:fix inline` directives:** Library maintainers on Go 1.26+
  can annotate deprecated wrapper functions with `//go:fix inline` so downstream
  consumers running `go fix ./...` automatically inline replacements at call sites.
- **Upgrade workflow:** Bump the `go` line in `go.mod`, run `go fix -diff ./...`,
  review the diff for readability, apply `go fix ./...`, and re-run `go test -race ./...`
  and `golangci-lint run`. Never mix a large `go fix` sweep with unrelated behavioral
  changes in the same commit.

## Standalone `govulncheck` Reachability Scanning

Keep vulnerability auditing in **`govulncheck`** (`golang.org/x/vuln/cmd/govulncheck`)
rather than generic CVE scanners or linters. `govulncheck` queries the Go Vulnerability
Database (`vuln.go.dev`, OSV format) and performs symbol-level call-graph reachability
analysis across stdlib and third-party dependencies so CI alerts on vulnerabilities
your code can actually execute.

```sh
# Track via Go 1.24+ tool directive
go get -tool golang.org/x/vuln/cmd/govulncheck

# Source-mode call-graph reachability scan (default for CI)
go tool govulncheck ./...

# Binary-mode scan against a compiled release artifact
go tool govulncheck -mode=binary ./bin/app

# Emit SARIF for GitHub Code Scanning uploads
go tool govulncheck -format=sarif ./... > govulncheck.sarif
```

- **Source vs. binary vs. module modes:** Use source mode (`./...`) on pull requests
  for full call-stack traces; run `-mode=binary` against built release binaries and
  container payloads to verify the exact stdlib version and build tags shipped; add
  `-scan=module` only when a compliance policy also requires reporting unreachable
  module vulnerabilities.
- **Air-gapped environments:** Mirror the OSV vulnerability database internally and
  pass `-db file:///path/to/vulndb` (or an internal HTTPS mirror URL) rather than
  skipping `govulncheck`.
- **Remediation priority:** Fix reachable stdlib vulnerabilities by updating the Go
  toolchain (`go` / `toolchain` directive and container builder image); fix reachable
  dependency vulnerabilities by upgrading the affected module and running `go mod tidy`.
