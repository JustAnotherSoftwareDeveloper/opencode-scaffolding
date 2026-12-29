# Modules, Workspaces, And Tool Directives

Manage Go module graphs, developer CLI tools, and multi-module repositories with native
`go` command directives rather than ad-hoc shell scripts or legacy blank-import shims.

## Module And Toolchain Directives

- **`go` directive as language floor:** Set `go 1.27` (or the repository's supported
  `Go 1.24+` brownfield floor) in `go.mod`. The `go` line controls language semantics,
  stdlib availability checked by `go vet`'s `stdversion` analyzer, and minimum consumer
  toolchain requirements.
- **`toolchain` directive:** Let `go` record a `toolchain go1.x.y` line only when a
  newer toolchain is required for security fixes or build features without bumping the
  minimum language version for downstream library consumers. Set `GOTOOLCHAIN=local` in
  air-gapped CI images so builds fail fast instead of attempting network downloads.
- **Go 1.27+ `go mod tidy` consolidation:** Modern `go mod tidy` normalizes `go.mod`
  into two clean `require` blocks (direct dependencies first, `// indirect` dependencies
  second). Avoid hand-editing fragmented `require` blocks; run `go mod tidy` after every
  dependency change.
- **Go 1.25+ `ignore` directive:** Declare `ignore ./web/node_modules` or
  `ignore ./dist` in `go.mod` so package patterns (`./...`) and module tooling skip
  non-Go build artifacts and large generated trees cleanly.

## Tool Directives Replacing `tools.go`

Go 1.24+ natively tracks executable developer tools in `go.mod` via `tool` directives,
replacing the legacy `//go:build tools` `tools.go` blank-import pattern.

```sh
# Add a version-pinned tool to go.mod
go get -tool github.com/sqlc-dev/sqlc/cmd/sqlc
go get -tool golang.org/x/vuln/cmd/govulncheck

# Run the pinned tool using the Go build cache
go tool sqlc generate
go tool govulncheck ./...
```

- **Library pollution gotcha:** Adding heavy codegen tools (`sqlc`, `controller-gen`,
  `ent`) directly to a **reusable library's** root `go.mod` pulls their dependencies
  into the library's module graph and `go.sum`, inflating downstream consumer fetches
  even though consumers do not compile those tools. Isolate heavy tools in a dedicated
  `tools.mod` file and invoke them with `go tool -modfile=tools.mod <name>`, or keep
  them in a non-published repository's root `go.mod`.
- **Keep `tools.go` on older brownfield floors:** Preserve an existing `tools.go` only
  when a repository must remain compatible with `Go 1.23` or earlier.

## Multi-Module Workspaces (`go.work`)

Use `go.work` (`go work init ./service ./pkg/sdk`) to develop and test interdependent
local Go modules together without temporary `replace` directives in `go.mod`.

- **Local vs. committed workspaces:** Keep `go.work` and `go.work.sum` gitignored in
  most repositories so each module stays independently buildable. Commit `go.work` only
  in deliberate multi-module monorepos where all modules are always checked out and
  released together.
- **CI hygiene gotcha:** Run CI checks with `GOWORK=off` for independently versioned
  modules so missing `go.mod` bumps or unpublished sibling API changes fail in CI rather
  than hiding behind workspace resolution.
- **Syncing versions:** Run `go work sync` to push workspace-selected minimum versions
  back into member `go.mod` files before tagging releases.

## Private Modules And `GOAUTH`

- **Bypass public proxy and checksum DB for private paths:** Configure
  `GOPRIVATE=github.com/myorg/*` (which automatically sets `GONOPROXY` and `GONOSUMDB`
  for matching prefixes).
- **Prefer Go 1.24+ `GOAUTH` over global git rewrites:** Use `GOAUTH` (for example,
  `GOAUTH=git` or a credential helper command) to authenticate HTTPS module fetches
  cleanly across CI and containers without mutating global `~/.gitconfig` `insteadOf`
  rules or storing plaintext tokens in `.netrc`.
