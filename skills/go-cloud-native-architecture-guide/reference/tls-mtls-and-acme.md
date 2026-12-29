# TLS, mTLS, And ACME

Build zero-downtime TLS 1.3 and mutual-TLS (mTLS) network services using Go's stdlib
`crypto/tls` dynamic hooks, automated ACME certificate management, and short-lived
SPIFFE/SPIRE workload identities.

For ephemeral in-memory PKI fixtures, protocol-floor assertions, and live rotation
verification tests, load `go-testing-guide` and see
`go-testing-guide -> reference/network-chaos-and-tls-testing.md`.

## Hardened TLS 1.3 Posture

Go's `crypto/tls` implementation is pure Go, memory-safe, and actively hardened by the
Go team. Anchor every listener and client on strict stdlib defaults:

- **Enforce `MinVersion: tls.VersionTLS13` by default** for internal services, modern
  API gateways, and mesh traffic. Drop to `tls.VersionTLS12` only when documented
  external clients require TLS 1.2; never allow TLS 1.0 or 1.1.
- **Do not hardcode stale `CipherSuites` lists:** Go ignores `CipherSuites` for TLS 1.3
  and maintains secure, hardware-accelerated default AEAD suites (AES-GCM, ChaCha20-Poly1305)
  for TLS 1.2, automatically disabling weak suites as standards evolve. Override
  `CipherSuites` only for explicit compliance mandates.
- **Configure ALPN (`NextProtos`) deliberately:** Let `http.Server` configure `h2` and
  `http/1.1` automatically when calling `ServeTLS`, or include `"h2"`, `"http/1.1"`
  explicitly when wrapping a custom `tls.NewListener`.

## Zero-Downtime Certificate Rotation (`GetCertificate` And `GetConfigForClient`)

Never load static `Certificates: []tls.Certificate{...}` at startup if a daemon runs
longer than its certificate lifetime. Rotate certificates without dropping connections
using `crypto/tls` callbacks:

- **Single-tenant leaf rotation (`GetCertificate` / `GetClientCertificate`):** Store
  the parsed `*tls.Certificate` in an `atomic.Pointer[tls.Certificate]` updated by a
  file watcher (fsnotify/polling) or SIGHUP reloader. `GetCertificate` returns the
  current pointer in nanoseconds with zero lock contention:

```go
type CertReloader struct {
	current atomic.Pointer[tls.Certificate]
}

func (r *CertReloader) Reload(certFile, keyFile string) error {
	cert, err := tls.LoadX509KeyPair(certFile, keyFile)
	if err != nil {
		return fmt.Errorf("load TLS keypair: %w", err)
	}
	r.current.Store(&cert)
	return nil
}

func (r *CertReloader) GetCertificate(*tls.ClientHelloInfo) (*tls.Certificate, error) {
	cert := r.current.Load()
	if cert == nil {
		return nil, errors.New("no TLS certificate loaded")
	}
	return cert, nil
}
```

- **Multi-tenant SNI or rotating CA trust bundles (`GetConfigForClient`):** `GetCertificate`
  cannot rotate `ClientCAs` (the mTLS trust pool) or vary `ClientAuth` per hostname.
  When rotating trust bundles or serving distinct tenants by `hello.ServerName`, build
  a pre-validated immutable `*tls.Config` snapshot on each reload, swap it via
  `atomic.Pointer[tls.Config]`, and return it from `GetConfigForClient`. Never mutate
  a `*tls.Config` after handing it to a listener.

## Mutual TLS And Identity Verification

Enforce mTLS cleanly for service-to-service and agent-to-control-plane channels:

- **Require verified client certs:** Set `ClientAuth: tls.RequireAndVerifyClientCert`
  and populate `ClientCAs` with only the dedicated internal CA pool (never merge public
  system roots into `ClientCAs`).
- **Authorize identity beyond chain validity:** Standard X.509 verification proves a
  client cert was signed by `ClientCAs`, not *which* workload is calling. Use
  `VerifyPeerCertificate` or `VerifyConnection` (`tls.ConnectionState.VerifiedChains`)
  to enforce exact DNS SAN, URI SAN, or SPIFFE ID authorization before accepting traffic:

```go
VerifyConnection: func(cs tls.ConnectionState) error {
	if len(cs.VerifiedChains) == 0 || len(cs.VerifiedChains[0]) == 0 {
		return errors.New("missing verified client certificate chain")
	}
	leaf := cs.VerifiedChains[0][0]
	for _, uri := range leaf.URIs {
		if isAuthorizedWorkload(uri.String()) {
			return nil
		}
	}
	return fmt.Errorf("unauthorized peer identity: %q", leaf.Subject.CommonName)
},
```

- **Avoid `InsecureSkipVerify: true` in production:** If connecting to peers with
  pinned self-signed or non-standard SANs, set `InsecureSkipVerify: true` **only** when
  paired with a full custom `VerifyConnection` that runs `x509.Certificate.Verify`
  against an explicit root pool and verifies the expected peer identity.

## ACME Automation Patterns

Choose the ACME integration boundary based on deployment topology:

- **Single-node Go daemon (`golang.org/x/crypto/acme/autocert`):** Suitable for simple
  single-instance edge binaries serving HTTP-01 or TLS-ALPN-01 challenges. Always
  configure:
  1. A strict **`HostPolicy`** allowlist (`autocert.HostWhitelist(...)` or database
     lookup) — omitting `HostPolicy` allows attackers to trigger unbounded ACME
     issuance for arbitrary SNI hostnames and exhaust CA rate limits.
  2. A durable **`Cache`** (`autocert.DirCache` on persistent storage) so restarts do
     not burn Let's Encrypt duplicate-certificate quotas.
- **Multi-instance / clustered edge proxies (Caddy / `certmagic` pattern):** When
  multiple replicas terminate TLS behind an L4 load balancer, use a coordinated ACME
  manager (`github.com/caddyserver/certmagic` or equivalent distributed storage lock)
  sharing certificate state and challenge tokens across nodes, and support DNS-01
  challenges for wildcard or non-public endpoints.
- **Kubernetes workloads (`cert-manager`):** Inside Kubernetes clusters, avoid
  embedding ACME clients directly inside every Go service. Delegate issuance and
  renewal to `cert-manager` and consume the resulting Kubernetes `Secret` mount via a
  file-watching `GetCertificate` / `GetConfigForClient` reloader.

## SPIFFE And SPIRE Workload Identity

For zero-trust service meshes and host-to-control-plane daemons, replace long-lived
static TLS certs with short-lived **SPIFFE X.509 SVIDs** (`spiffe://<trust-domain>/<workload>`)
minted by a local SPIRE agent over a Unix domain socket:

- **Use `github.com/spiffe/go-spiffe/v2` (`workloadapi.NewX509Source` + `tlsconfig`):**
  `X509Source` streams automatic SVID and trust-bundle rotations in the background,
  wiring straight into `tlsconfig.MTLSServerConfig(source, source, tlsconfig.AuthorizeID(...))`
  and `tlsconfig.MTLSClientConfig(...)`.
- **Keep trust-domain authorization explicit:** Authorize exact workload IDs
  (`AuthorizeID`) or narrow allowlists (`AuthorizeOneOf` / `AuthorizeMemberOf`) rather
  than `AuthorizeAny()`, and fail closed if the SPIRE Workload API socket is
  unreachable at startup.
