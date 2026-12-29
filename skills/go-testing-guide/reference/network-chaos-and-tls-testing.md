# Network Chaos And TLS Testing

Test network daemons, reverse proxies, and mTLS services against adversarial wire
conditions—partial reads, stalled peers, TCP half-closes, resets, expired certificates,
and live config reloads—using fast in-memory seams rather than flaky real-network sleeps.

## In-Memory Streams With `net.Pipe()`

`net.Pipe()` creates a synchronous, unbuffered in-memory full-duplex `net.Conn` pair
where every `Write` blocks until the peer consumes the bytes via `Read`:

- **Why `net.Pipe()` beats loopback sockets for protocol unit tests:** Zero ephemeral
  port allocation, zero kernel TCP send-buffer hiding of backpressure bugs, instant
  teardown, and full durable-blocking compatibility inside Go 1.25+ `testing/synctest`
  bubbles.
- **Watch for synchronous deadlock in tests:** Because `net.Pipe()` has no internal
  buffer, always run one peer (client or server) in a separate goroutine and close both
  ends via `t.Cleanup`.

## Custom `net.Conn` Fault Injection

Wrap `net.Conn` (from `net.Pipe()` or a local listener) in small fault-injecting
adapters to verify framing, retry, and proxy resilience deterministically:

- **1-byte / fragmented writes and reads:** Split writes into 1-byte chunks (or odd
  frame boundaries) to catch parsers that assume a single `Read` returns a complete
  packet or header line.
- **Stalled peers and deadline enforcement:** Block `Read` or `Write` until the
  connection's deadline expires (or `synctest` advances fake time) and assert that
  `http.Server` (`ReadHeaderTimeout`, `ReadTimeout`, `IdleTimeout`) and
  `httputil.ReverseProxy` (`ResponseHeaderTimeout`, `DialContext` timeout) terminate
  stalled streams promptly without leaking goroutines.
- **TCP half-close and abrupt resets:** Test both graceful `CloseWrite()` (client
  finishes request body while still reading response) and abrupt `Close()` mid-body
  (verifying upstream cancellation propagates via `r.Context()` to abort backend work).
- **Backpressure and concurrency limits:** Pair a slow-reading downstream `net.Pipe()`
  peer with a bounded-concurrency proxy handler to verify that exceeding max in-flight
  connections returns `503 Service Unavailable` or sheds load without unbounded buffer
  growth.

```go
type trickleConn struct {
	net.Conn
	maxChunk int
}

func (c *trickleConn) Read(p []byte) (int, error) {
	if len(p) > c.maxChunk {
		p = p[:c.maxChunk]
	}
	return c.Conn.Read(p)
}
```

## Ephemeral Self-Signed PKI And mTLS Testing

Never commit static `.pem` certificates that silently expire in CI months later.
Generate ephemeral ECDSA (P-256) or Ed25519 root CAs, server certificates, and client
certificates in memory at test time with `crypto/x509` and `crypto/ecdsa`:

```go
type testPKI struct {
	caCert *x509.Certificate
	caKey  crypto.Signer
	caPool *x509.CertPool
}

func newTestPKI(t *testing.T) *testPKI {
	t.Helper()
	key, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		t.Fatalf("generate CA key: %v", err)
	}
	tmpl := &x509.Certificate{
		SerialNumber:          big.NewInt(1),
		Subject:               pkix.Name{CommonName: "test-ca"},
		NotBefore:             time.Now().Add(-time.Hour),
		NotAfter:              time.Now().Add(time.Hour),
		KeyUsage:              x509.KeyUsageCertSign | x509.KeyUsageCRLSign,
		BasicConstraintsValid: true,
		IsCA:                  true,
	}
	der, err := x509.CreateCertificate(rand.Reader, tmpl, tmpl, &key.PublicKey, key)
	if err != nil {
		t.Fatalf("create CA cert: %v", err)
	}
	cert, err := x509.ParseCertificate(der)
	if err != nil {
		t.Fatalf("parse CA cert: %v", err)
	}
	pool := x509.NewCertPool()
	pool.AddCert(cert)
	return &testPKI{caCert: cert, caKey: key, caPool: pool}
}
```

Test every TLS and mTLS security invariant explicitly:

- **Handshake enforcement:** Verify `tls.RequireAndVerifyClientCert` rejects clients
  presenting no certificate, a certificate signed by a rogue CA, an expired certificate
  (`NotAfter: time.Now().Add(-time.Minute)`), or a wrong SAN/DNSName/IP SAN.
- **Protocol floor:** Assert `MinVersion: tls.VersionTLS13` (or approved `tls.VersionTLS12`
  floor) rejects downgraded `MaxVersion: tls.VersionTLS11` clients during handshake.
- **Live certificate rotation (`GetCertificate` / `GetClientCertificate`):**
  1. Start a TLS server with a swappable cert store wired to `tls.Config.GetCertificate`.
  2. Connect client 1 and assert `resp.TLS.PeerCertificates[0].SerialNumber` matches
     certificate serial `A`.
  3. Atomically swap the active certificate to serial `B` (without restarting the
     listener).
  4. Verify an existing keep-alive connection continues serving cleanly while a new TLS
     handshake (`DisableKeepAlives: true` or fresh `http.Transport`) receives serial `B`.

## Zero-Downtime Reload And Graceful Drain Tests

For Caddy/Tailscale-class daemons that reload configuration or drain active connections:

- **Drain verification:** Open an in-flight slow request blocked on a test-controlled
  channel, trigger graceful shutdown (`srv.Shutdown(ctx)` or `SIGHUP`/`SIGTERM` reload),
  assert new connections receive either the reloaded config or connection refusal, then
  unblock the in-flight request and verify it finishes with `200 OK` before `Shutdown`
  returns.
- **Listener cleanup:** Assert Unix domain sockets or temp socket paths inside
  `t.TempDir()` are unlinked cleanly on shutdown and a subsequent reload binds cleanly.
- **Keep reload tests deterministic:** Synchronize on explicit readiness channels
  (after `net.Listen` succeeds) and completion channels rather than wall-clock sleeps.
