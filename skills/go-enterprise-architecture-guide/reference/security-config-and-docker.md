# Security, Config, And Docker

Harden Enterprise Go services with fail-fast typed configuration, kernel-enforced
`os.Root` filesystem confinement, strict OIDC/JWT and TLS defaults, secret hygiene, and
non-root read-only container runtime posture.

For multi-stage static `Dockerfile` templates, BuildKit cache mounts,
`distroless`/`scratch` base-image selection, and `ko` daemonless OCI builds, load
`go-tooling-guide` and consult
`go-tooling-guide -> reference/containers-distroless-and-ko.md`. For code-level
`os.Root` patterns, load `go-style-guide` and consult
`go-style-guide -> reference/errors-and-resource-safety.md`.

## Fail-Fast Typed Configuration

Parse, normalize, and validate all configuration into one immutable struct during
startup before binding network ports or launching background workers:

- **Validate invariants eagerly:** Reject missing required secrets (`DATABASE_URL`,
  signing keys), non-positive timeouts, out-of-range pool sizes, or unsafe production
  flags (disabled TLS verification, wildcard CORS with credentials) at boot with a
  clear error listing every failing field.
- **Avoid global config lookups:** Pass the validated `Config` (or narrow sub-structs
  like `HTTPConfig`, `DBConfig`) explicitly into constructors rather than reading
  `os.Getenv` inside domain packages.
- **Config sources:** In containerized services, prefer typed environment-variable
  loading (or `github.com/knadh/koanf/v2` when combining files and env overrides); in
  CLIs, layer defaults -> config file -> env -> flags as defined in
  [CLI And Dev-Tool Architecture](cli-and-dev-tool-architecture.md).

## Filesystem Confinement (`os.Root`) And Input Hardening

- **Confine untrusted file access with `os.Root` (`Go 1.24+`):** Whenever a service
  reads or writes files using request-derived paths (uploads, templates, plugin
  bundles, tenant exports), open the base directory with `os.OpenRoot(baseDir)` and
  perform all file operations through the `*os.Root` handle (`root.ReadFile` /
  `root.WriteFile` on Go 1.25+; `root.Open` / `root.Create` on Go 1.24). Never rely on
  `filepath.Clean` + `strings.HasPrefix` alone—it remains vulnerable to symlink escapes
  and TOCTOU races.
- **Layered ingress defense:** Combine `http.MaxBytesReader` body caps,
  `encoding/json/v2` with `json.RejectUnknownMembers(true)`, parameterized SQL via
  `sqlc`/`pgx/v5` (never string-concatenated SQL), and SSRF protection (allowlisting
  outbound hosts or blocking loopback/link-local/RFC 1918 `netip.Addr` ranges in custom
  `net.Dialer.Control` hooks when fetching user-supplied URLs).

## Authentication, Authorization, And TLS Defaults

- **OIDC / OAuth2 JWT validation:** Verify cryptographic signatures against cached
  JWKS keys, enforce an explicit algorithm allowlist (rejecting `alg: none` and
  unexpected symmetric/asymmetric confusion), and validate `iss`, `aud`, `exp`, and
  `nbf` claims in auth middleware before attaching a typed principal to `ctx`.
- **Enforce object-level authorization in the domain:** Middleware authenticates *who*
  the caller is; domain services verify *whether* that principal owns or may access the
  requested tenant/resource (preventing broken object-level authorization / IDOR).
- **Constant-time secret comparisons:** Compare webhook HMAC signatures, API keys, and
  CSRF tokens exclusively with `crypto/subtle.ConstantTimeCompare`, and generate random
  tokens exclusively with `crypto/rand` (`rand.Text()` on Go 1.24+), never `math/rand`.
- **Hardened TLS defaults:** Require `MinVersion: tls.VersionTLS13` (or
  `tls.VersionTLS12` only when documented legacy clients require it). Never ship
  `InsecureSkipVerify: true` in production code paths.

## Secret Hygiene

- Keep credentials, private keys, and API tokens out of git repositories, container
  image layers, CLI argument lists (`ps` visibility), and error messages.
- Wrap secret string fields in named types implementing `slog.LogValuer` (returning
  `"[REDACTED]"`) and omit them from `fmt.Stringer` and JSON serialization (`json:"-"`).
- Prefer short-lived workload identity (OIDC federation, cloud IAM roles, SPIFFE/SVID
  certificates) over static long-lived API keys wherever the platform supports it.

## Container Runtime Security Posture

Design Enterprise Go binaries to run safely under strict container security policies:

- **Non-root execution:** Assume the container runs as an unprivileged user (such as
  `nonroot` UID `65532`) with all Linux capabilities dropped (`drop: ["ALL"]`) and
  `allowPrivilegeEscalation: false`. Bind unprivileged ports (`>= 1024`, e.g., `8080`).
- **Read-only root filesystem:** Design services to operate with
  `readOnlyRootFilesystem: true`; write any ephemeral scratch files strictly to an
  explicit mounted `/tmp` directory (honoring `os.TempDir()`).
- **Minimal runtime surface and vulnerability scanning:** Ship static `CGO_ENABLED=0`
  binaries into `distroless` or `scratch` images (zero shell, zero package manager) and
  audit binaries with `govulncheck` before release promotion.
