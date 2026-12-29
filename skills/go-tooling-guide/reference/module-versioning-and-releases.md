# Module Versioning And Releases

Publish reusable Go modules with strict Semantic Import Versioning, pre-tag API
compatibility verification, clean retractions, and reproducible VCS build metadata.

## Semantic Import Versioning (SIV)

Go embeds major versions `v2+` directly into the module import path so a consumer binary
can safely link `v1` and `v2` side by side without diamond-dependency collisions:

- **`v0.x.y`:** Pre-1.0 unstable API; breaking changes are permitted between minor tags.
- **`v1.x.y`:** Strict backward compatibility across all exported types, functions,
  methods, struct fields, and behavior.
- **`v2.x.y` and higher:** Append `/vN` to the `module` line in `go.mod` (for example,
  `module example.com/myorg/mylib/v2`) and update every internal and consumer import
  path to match (`import "example.com/myorg/mylib/v2/subpkg"`).
- **Major-branch vs. major-subdirectory layout:**
  - **Major branch (default):** Bump `module .../v2` on `main` and keep a `v1`
    maintenance branch for security patches. Keeps repository layout flat and simple.
  - **Major subdirectory (`v2/`):** Use only when actively co-developing `v1` and `v2`
    in the same branch and wanting older tooling to stay on the root module.
- **Multi-module repositories:** Tag nested submodules with their directory prefix:
  `<subdir>/vX.Y.Z` (for example, `providers/env/v2.0.0`). Avoid splitting a repo into
  multiple `go.mod` files unless independent release cadences or heavy optional
  dependencies genuinely require it.

## Retracting Broken Releases

Once a tag is fetched through `proxy.golang.org` and recorded in `sum.golang.org`, its
contents are permanently immutable. **Never delete, move, or force-push a published git
tag**—doing so causes checksum mismatch errors for every downstream user.

Instead, declare `retract` directives in `go.mod` and publish a new higher patch or
minor tag:

```go
module example.com/myorg/mylib

go 1.27

retract (
	v1.2.0 // Accidental publish with broken SQL migration embed
	[v1.3.0, v1.3.2] // Panic on empty header slice; upgrade to v1.3.3
)
```

Keep the rationale comment immediately above or beside each `retract` entry—`go list`
and `pkg.go.dev` surface that comment directly to users.

## Pre-Release Verification With `gorelease`

Before tagging a `v1.x` or `v2+` release, verify exported API compatibility, module
path accuracy, and `go.mod` tidiness with `golang.org/x/exp/cmd/gorelease`:

```sh
# Compare working tree against the latest published release
go run golang.org/x/exp/cmd/gorelease@latest -base=v1.4.0 -version=v1.5.0
```

- **Clean consumer smoke check:** Validate that a separate temporary module importing
  your package compiles and passes tests cleanly (`go mod tidy && go test ./...`),
  catching leaked `replace` directives, missing generated files, or accidental
  `internal/` exposure.
- **Exclude non-Go bulk from module zips:** Keep large test fixtures, docs binaries, or
  unrelated subtrees out of tagged library commits so module downloads stay fast.

## Reproducible VCS Build Metadata And Proxy Indexing

- **Built-in VCS stamping:** Go automatically embeds `vcs`, `vcs.revision`, `vcs.time`,
  and `vcs.modified` into `runtime/debug.ReadBuildInfo()` when building inside a git
  checkout (`-buildvcs=true` default). Release pipelines should verify the tree is clean
  (`git status --porcelain` empty) so `vcs.modified` stays `false`.
- **Proxy indexing:** Public modules become available on `proxy.golang.org` and
  `pkg.go.dev` on the first fetch (`GOPROXY=https://proxy.golang.org go list -m example.com/myorg/mylib@v1.5.0`).
- **Release authorization boundary:** Run `gorelease`, `go mod tidy`, and local
  verification freely; never create or push public git tags or trigger external proxy
  indexing without explicit release authorization.
