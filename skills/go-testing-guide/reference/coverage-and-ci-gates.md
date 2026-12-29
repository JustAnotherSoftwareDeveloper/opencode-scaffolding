# Coverage And CI Gates

Measure meaningful test coverage across both unit packages and compiled integration
binaries, emit machine-readable CI telemetry, and keep suite runtime bounded. For
GitHub Actions workflow YAML, Go toolchain caching, `golangci-lint` v2, and
`govulncheck` sequencing, load `go-tooling-guide` and consult
`go-tooling-guide -> reference/dependency-governance-and-ci.md`.

## Unit And Cross-Package Coverage

Collect coverage with `-covermode=atomic` whenever `-race` is active (`-race` selects
`atomic` mode automatically, but specifying it explicitly keeps scripts consistent
across environments):

```sh
go test -race -count=1 -covermode=atomic -coverpkg=./... -coverprofile=coverage.out ./...
go tool cover -func=coverage.out
```

- **Use `-coverpkg=./...` for integration attribution:** Without `-coverpkg`, tests in
  `package api_test` or `internal/http` only record coverage for their own package,
  under-reporting domain packages exercised across package boundaries.
- **Inspect uncovered branches visually when auditing:** Run
  `go tool cover -html=coverage.out -o coverage.html` locally to inspect untested error
  paths and boundary guards rather than chasing aggregate line percentages blindly.
- **Exclude generated code from coverage thresholds:** Filter generated artifacts
  (`*_sql.go`, `*.pb.go`, `*_connect.go`, `zz_generated.*.go`) when computing CI
  coverage deltas so teams do not write synthetic tests to cover code generators.

## Integration And CLI Binary Coverage (`go build -cover`)

Standard `go test -cover` misses code paths executed by compiled CLI binaries, daemon
subprocesses, or end-to-end `kind` / container smoke suites. Go supports native
coverage instrumentation on compiled binaries via `go build -cover` and `go tool covdata`:

```sh
mkdir -p cov/unit cov/bin cov/merged

# 1. Unit tests emitting binary coverage data
go test -race -count=1 -cover ./... -args -test.gocoverdir="$PWD/cov/unit"

# 2. Compiled binary exercised by black-box CLI or e2e tests
go build -cover -coverpkg=./... -o bin/app ./cmd/app
GOCOVERDIR="$PWD/cov/bin" ./bin/app validate ./testdata/sample.yaml

# 3. Merge and report combined coverage
go tool covdata merge -i=cov/unit,cov/bin -o=cov/merged
go tool covdata percent -i=cov/merged
go tool covdata textfmt -i=cov/merged -o=coverage.out
```

- **Graceful shutdown matters for `GOCOVERDIR`:** A `-cover` binary writes its profile
  when `main` returns or `os.Exit` runs; processes killed with `SIGKILL` drop coverage
  counters. Send `SIGTERM` and wait for clean exit in daemon integration tests.
- **Never ship `-cover` binaries:** Keep `-cover` strictly in test/CI build targets;
  production release builds must stay uninstrumented.

## Structured Test Output, Timeouts, And Sharding

- **Emit `-json` in CI:** Run `go test -race -json -count=1 ./...` and pipe into CI
  reporters (such as `gotestsum` or native JUnit converters) to get per-test durations,
  skip reasons, and failure attribution without losing streaming failure output.
- **Tighten `-timeout` per tier:** `go test` defaults to a 10-minute package timeout,
  which masks deadlocks for too long during fast unit feedback. Set `-timeout=2m` for
  unit suites and reserve longer budgets (`-timeout=10m` or `-timeout=20m`) for
  `testcontainers-go`, `envtest`, or `kind` jobs.
- **Shard large monorepos by package list:** Partition packages deterministically across
  parallel CI runners rather than splitting tests inside one package manually:

```sh
# Run shard 1 of 4
pkgs=$(go list ./... | awk 'NR % 4 == 1')
go test -race -count=1 $pkgs
```

- **Run `go vet` alongside test compilation:** Remember that `go test` runs a curated
  high-confidence subset of `go vet` analyzers automatically (such as `stdversion`,
  `atomic`, `errorsas`, and `printf`), while full static analysis (including `waitgroup`
  and `copylocks`) belongs in the dedicated `go vet ./...` and `golangci-lint` gates
  documented in `go-tooling-guide -> reference/dependency-governance-and-ci.md`.

## Coverage Gate Threshold Posture

- **Gate changed and critical packages, not vanity global averages:** Enforce strict
  branch/statement scrutiny on domain logic, auth/authorization middleware, parsers,
  and reconciler decision paths, while accepting lower coverage on thin `cmd/` wiring.
- **Never weaken assertions to hit a number:** A test that executes lines without
  asserting returned values, state transitions, or error semantics inflates coverage
  while providing zero regression protection.
- **Require explicit coverage-skip visibility:** Surface skipped integration tests
  (`-json` `Action: "skip"`) in CI summaries so a missing Docker socket or missing
  `KUBEBUILDER_ASSETS` directory cannot quietly produce a green build.
