# Linting And Formatting V2

Standardize greenfield Go repositories on **`golangci-lint` v2** with an explicit
`version: "2"` configuration. Preserve an existing v1 configuration in brownfield
repositories unless a v2 migration is requested.

## Breaking Schema Changes In V2

Writing v1 YAML keys under a `golangci-lint` v2 binary fails immediately. Every v2
config requires these structural shifts:

- **Top-level `version: "2"` is mandatory:** Omit it and `golangci-lint` v2 rejects the
  file.
- **Formatters split from linters:** `gofmt`, `gofumpt`, `goimports`, and `gci` move
  out of `linters.enable` into a top-level `formatters:` section and run via
  `golangci-lint fmt` (check-only in CI with `golangci-lint fmt --diff`). Listing a
  formatter under `linters.enable` fails config validation.
- **`linters.default` replaces `enable-all`/`disable-all`:** Choose `standard`
  (recommended baseline), `none` (explicit allowlist), `fast`, or `all`.
- **`stylecheck` and `gosimple` merged into `staticcheck`:** Remove `stylecheck` and
  `gosimple` from `linters.enable` and configure `ST*`/`S*` rules under
  `linters.settings.staticcheck.checks`.
- **Settings and exclusions split by domain:** Use `linters.settings`,
  `linters.exclusions`, `formatters.settings`, and `formatters.exclusions` instead of
  v1's `linters-settings` and `issues.exclude-rules`.
- **Path resolution default:** `run.relative-path-mode` defaults to `cfg`, resolving
  paths relative to `.golangci.yml` rather than the caller's working directory.

## Greenfield `.golangci.yml` Baseline

```yaml
version: "2"

run:
  timeout: 5m

linters:
  default: standard
  enable:
    - bodyclose
    - contextcheck
    - errcheck
    - errorlint
    - exhaustive
    - gocritic
    - gosec
    - misspell
    - nilerr
    - nolintlint
    - revive
    - staticcheck
    - unconvert
    - unparam
  settings:
    errcheck:
      check-type-assertions: true
    exhaustive:
      default-signifies-exhaustive: true
    nolintlint:
      require-explanation: true
      require-specific: true
    staticcheck:
      checks: ["all"]
  exclusions:
    generated: lax
    presets:
      - std-error-handling
      - common-false-positives
    rules:
      - path: _test\.go
        linters:
          - errcheck
          - gosec

formatters:
  enable:
    - gofumpt
    - goimports
  settings:
    gofumpt:
      extra-rules: true
    goimports:
      local-prefixes:
        - github.com/myorg/myrepo
  exclusions:
    generated: lax
```

- **Keep `linters.default: standard` plus targeted additions:** Avoid `default: all` in
  greenfield repositories—it breaks CI whenever a new linter lands in a minor
  `golangci-lint` release.
- **Keep `exclusions.generated: lax` (or `strict`):** Prevents noisy lint failures on
  `sqlc`, `buf`, `controller-gen`, `ent`, and `bpf2go` output marked with
  `// Code generated ... DO NOT EDIT.`.

## Formatting And Suppression Discipline

- **Run format checks separately from lint checks:** Run `golangci-lint fmt --diff` in
  CI alongside `golangci-lint run`. Use `gofumpt` for stricter greenfield formatting
  (falling back to `gofmt` in brownfield repositories that already standardize on
  vanilla `gofmt`).
- **Require specific, explained suppressions:** With `nolintlint` configured above,
  every suppression must name the exact linter and reason:
  `//nolint:gosec // G115: bounded by validated port range 1..65535`. Reject blanket
  `//nolint` directives.

## Migrating Brownfield V1 Configs

Migrate existing v1 configs with the built-in tool rather than manual translation:

```sh
golangci-lint migrate
golangci-lint config verify
golangci-lint fmt --diff
golangci-lint run
```

Inspect the migrated YAML to confirm `formatters` contains the repo's previous
formatting linters, `staticcheck` captures prior `stylecheck`/`gosimple` exclusions,
and `exclusions.paths` matches the v2 `cfg` relative-path mode.
