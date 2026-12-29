# Codegen With Sqlc, Buf, And Kubebuilder

Keep generated Go code reproducible, pinned to exact generator versions, and continuously
checked for drift in CI. Never hand-edit files carrying a `// Code generated ... DO NOT EDIT.`
header.

## Deterministic Codegen And Drift Checks

- **Pin generators via `go.mod` `tool` directives (or `tools.mod`):** Track Go-based
  generators with `go get -tool <pkg>` (using `-modfile=tools.mod` for published
  libraries) and invoke them through `go tool <name>` inside `//go:generate` directives
  or `Makefile` targets so every developer and CI runner generates identical output.
- **Commit generated Go code (default):** Committing generated `.go` files lets
  `go build`, `go test`, and downstream `go get` consumers work without installing
  external generators (`protoc`, `buf`, `sqlc`, `clang`).
- **Enforce zero drift in CI:** Run the generator target in CI and fail the build if
  tracked or untracked generated files change:

```sh
make generate
git diff --exit-code
test -z "$(git status --porcelain)"
```

## SQL Codegen With `sqlc`

Configure `sqlc` (`version: "2"`) against `pgx/v5` and point `schema` directly at the
repository's `goose` SQL migrations directory so migrations and generated query code
never diverge:

```yaml
version: "2"
sql:
  - engine: postgresql
    queries: internal/storage/queries
    schema: internal/storage/migrations
    gen:
      go:
        package: sqlcgen
        out: internal/storage/sqlcgen
        sql_package: pgx/v5
        emit_json_tags: true
        emit_empty_slices: true
        overrides:
          - db_type: uuid
            go_type:
              import: github.com/google/uuid
              type: UUID
```

- Run `go tool sqlc generate` followed by `go tool sqlc vet` in CI to catch invalid SQL,
  type mismatches, and unsafe query patterns before tests run.
- Enable `emit_interface: true` only when a package boundary genuinely requires a narrow
  querier interface for fakes; prefer hand-written minimal consumer interfaces otherwise.

## Protobuf And ConnectRPC V2 With `buf`

Use `buf` (`buf.yaml` + `buf.gen.yaml`) for protobuf linting, breaking-change detection,
and ConnectRPC v2 (`connectrpc.com/connect/v2`) + `protovalidate` Go code generation:

```yaml
# buf.gen.yaml
version: v2
managed:
  enabled: true
  override:
    - file_option: go_package_prefix
      value: github.com/myorg/myrepo/gen
plugins:
  - local: protoc-gen-go
    out: gen
    opt: paths=source_relative
  - local: protoc-gen-connect-go
    out: gen
    opt: paths=source_relative
```

- Run `buf lint`, `buf breaking --against '.git#branch=main'`, and `buf generate` in CI.
- Pin `protoc-gen-go` and `protoc-gen-connect-go` (or use versioned Buf remote plugins
  if the repository policy allows remote codegen) so generated stubs stay aligned with
  the `connectrpc.com/connect/v2` dependency in `go.mod`.

## Kubernetes Codegen With `controller-gen`

Kubebuilder v4 projects drive CRD, RBAC, webhook, and `DeepCopy` generation from
`+kubebuilder:*` marker comments using `sigs.k8s.io/controller-tools/cmd/controller-gen`:

- `controller-gen object:headerFile="hack/boilerplate.go.txt" paths="./..."` regenerates
  `zz_generated.deepcopy.go` whenever API types under `api/v*/` change.
- `controller-gen rbac:roleName=manager-role crd webhook paths="./..." output:crd:artifacts:config=config/crd/bases`
  regenerates CRD OpenAPI/CEL schemas, RBAC roles, and webhook manifests.
- Always run `make manifests generate` after modifying any `*Spec`, `*Status`, validation
  marker, or `+kubebuilder:rbac` comment and verify zero diff in CI.

## Brownfield `ent` And `cilium/ebpf` `bpf2go`

- **`ent` (`entgo.io/ent` `v0.14+`):** For brownfield repositories using `ent`, pin
  `entgo.io/ent/cmd/ent` via `go get -tool entgo.io/ent/cmd/ent` and run
  `go tool ent generate ./ent/schema` (or preserve the repo's existing `go generate ./ent`
  directive) under the same CI drift check.
- **`cilium/ebpf` `bpf2go` (`Go 1.22+`):** For Go host agents or control planes loading
  compiled eBPF bytecode via `github.com/cilium/ebpf`, pin `bpf2go` in `go.mod` so the
  generator stays in exact lockstep with the runtime library:

```sh
go get -tool github.com/cilium/ebpf/cmd/bpf2go
```

```go
//go:generate go tool bpf2go -tags linux probe bpf/probe.c
```

Generating `bpf2go` artifacts requires `clang`/`llvm` and kernel BTF headers in the
generator environment; committing the generated Go/BPF scaffolding keeps ordinary Go
builds and tests working without C/LLVM toolchains installed.
