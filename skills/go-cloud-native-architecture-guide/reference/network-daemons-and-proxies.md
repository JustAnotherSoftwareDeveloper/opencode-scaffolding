# Network Daemons And Proxies

Design high-concurrency Go reverse proxies, L4/L7 gateways, and network daemons using
stdlib `net/http/httputil.ReverseProxy`, `net/netip`, `http.Protocols`, tuned upstream
connection pools, explicit backpressure, and graceful connection draining.

For code-level `net/netip` and `sync.Pool` idioms, load `go-style-guide` and see
`go-style-guide -> reference/cloud-native-and-systems-style.md`. For `net.Pipe()`
protocol harnesses, fault injection, and drain verification, load `go-testing-guide`
and see `go-testing-guide -> reference/network-chaos-and-tls-testing.md`.

## `httputil.ReverseProxy` With `Rewrite`

Use `ReverseProxy.Rewrite` (`func(*httputil.ProxyRequest)`) and never the deprecated
`Director` field. Before invoking `Rewrite`, `ReverseProxy` strips hop-by-hop headers
(RFC 9110 §7.6.1: `Connection`, `Keep-Alive`, `Proxy-Authenticate`,
`Proxy-Authorization`, `TE`, `Trailer`, `Transfer-Encoding`, `Upgrade`), untrusted
forwarding headers (`Forwarded`, `X-Forwarded-For`, `X-Forwarded-Host`,
`X-Forwarded-Proto`), and unparsable query parameters from `pr.Out` (while
automatically preserving valid `Upgrade` headers if the inbound request negotiated an
upgrade):

```go
proxy := &httputil.ReverseProxy{
	Rewrite: func(pr *httputil.ProxyRequest) {
		pr.SetURL(upstreamURL)
		pr.Out.Host = pr.In.Host // preserve original Host when backend routes by vhost
		if isTrustedEdge(pr.In.RemoteAddr) {
			// ReverseProxy already stripped X-Forwarded-For from pr.Out; copy prior
			// hops from pr.In only when the immediate peer is a trusted proxy.
			pr.Out.Header["X-Forwarded-For"] = pr.In.Header["X-Forwarded-For"]
		}
		pr.SetXForwarded()
	},
	Transport:     upstreamTransport,
	FlushInterval: -1, // flush immediately for SSE/streaming responses
	ErrorHandler:  proxyErrorHandler,
}
```

- **Prevent `X-Forwarded-For` spoofing:** Because `ReverseProxy` strips
  `X-Forwarded-For` from `pr.Out` before calling `Rewrite`, calling `pr.SetXForwarded()`
  alone safely records only the true peer IP on untrusted internet-facing listeners.
  Copy `pr.In.Header["X-Forwarded-For"]` into `pr.Out.Header` before `pr.SetXForwarded()`
  **only** when `pr.In.RemoteAddr` matches an explicit trusted `netip.Prefix` allowlist.
- **Streaming and WebSockets:** `ReverseProxy` automatically flushes responses with
  unknown `ContentLength` (`-1`) and preserves inbound `Connection: Upgrade` / `Upgrade`
  headers into `pr.Out` before `Rewrite`; explicitly delete or filter `Upgrade` inside
  `Rewrite` for routes that must reject WebSocket/protocol upgrades, and set
  `FlushInterval: -1` for low-latency SSE or streaming RPC proxying.
- **Upstream error isolation:** Provide a custom `ErrorHandler` that maps upstream dial
  timeouts (`504 Gateway Timeout`), refused connections (`502 Bad Gateway`), and
  canceled client contexts (`context.Canceled` — avoid noisy error logs when clients
  disconnect early) without leaking internal backend addresses.

## `http.Transport` Pool Tuning

Never leave `ReverseProxy.Transport` at `http.DefaultTransport` in high-throughput
proxies. `http.DefaultTransport` caps `MaxIdleConnsPerHost` at **2**, which forces
constant TCP/TLS handshake churn under concurrency:

- **Size idle pools to match upstream concurrency:** Set `MaxIdleConnsPerHost` equal
  to expected steady-state concurrent requests per backend (for example, `64`–`256`),
  set `MaxIdleConns` >= `backends * MaxIdleConnsPerHost`, and bound `MaxConnsPerHost`
  to shield backends from connection floods.
- **Bound every network phase explicitly:** Configure `net.Dialer{Timeout, KeepAlive}`,
  `TLSHandshakeTimeout`, `ResponseHeaderTimeout`, `ExpectContinueTimeout`, and
  `IdleConnTimeout` (shorter than upstream/load-balancer idle timeouts to avoid
  half-closed socket races).
- **Disable automatic compression on transparent proxies:** Set `DisableCompression: true`
  so the proxy forwards backend `Content-Encoding` verbatim instead of silently
  decompressing and re-encoding payloads.

## `net/netip` Value-Type Routing And ACLs

Use `net/netip` (`netip.Addr`, `netip.AddrPort`, `netip.Prefix`) across all routing
tables, CIDR matchers, trusted-proxy allowlists, and per-IP rate limiters:

- **Normalize IPv4-mapped IPv6 addresses:** Always call `addr.Unmap()` before policy
  lookups so `::ffff:10.0.0.1` and `10.0.0.1` never diverge in allowlists or deny lists.
- **Fast CIDR matching:** For small allowlists (<20 prefixes), linear scans over a
  pre-sorted `[]netip.Prefix` slice allocate zero memory and stay cache-hot; for large
  BGP/GeoIP routing tables, use a radix/ART trie keyed directly by `netip.Prefix`
  without converting addresses to strings or `[]byte`.

## `http.Protocols` For HTTP/1.1, HTTP/2, And `h2c`

Use Go 1.24+ stdlib `http.Protocols` on both `http.Server` and `http.Transport` to
declare supported wire protocols explicitly without pulling in `golang.org/x/net/http2/h2c`:

```go
var protos http.Protocols
protos.SetHTTP1(true)
protos.SetHTTP2(true)
protos.SetUnencryptedHTTP2(true) // h2c for trusted internal mesh / gRPC / ConnectRPC

srv := &http.Server{
	Addr:              ":8080",
	Handler:           handler,
	Protocols:         &protos,
	ReadHeaderTimeout: 5 * time.Second,
	IdleTimeout:       60 * time.Second,
}
```

- **Enable `UnencryptedHTTP2` (`h2c`) only inside trusted network boundaries** (sidecars,
  localhost, or mTLS-terminated mesh hops); public listeners must serve TLS with HTTP/2
  negotiated via ALPN.
- **Note `ReadTimeout` vs. long-lived streams:** For gRPC, ConnectRPC bidirectional
  streams, or WebSockets, set `ReadHeaderTimeout` strictly and enforce per-message or
  context deadlines inside handlers rather than a short global `ReadTimeout` that kills
  legitimate long-lived streams.

## Connection Draining And Bounded Concurrency

- **Graceful HTTP and L4 drain:** On shutdown, call `srv.Shutdown(drainCtx)` to stop
  accepting new connections and wait for active HTTP requests to complete. Because
  `http.Server.Shutdown` does **not** track hijacked connections (WebSockets) or raw
  L4 TCP proxies, track active hijacked/L4 connections via `ConnContext` / `ConnState`
  or a `sync.WaitGroup` and signal them via a shared `BaseContext` cancellation before
  enforcing a hard close deadline.
- **Backpressure before goroutine explosion:** Reject excess work at the listener or
  handler edge using a bounded semaphore (`chan struct{}` or `golang.org/x/sync/semaphore`)
  and per-client/per-route token buckets (`golang.org/x/time/rate`), returning
  `503 Service Unavailable` with `Retry-After` (or closing excess L4 accepts via a
  bounded `net.Listener` wrapper) rather than queuing unbounded goroutines in RAM.
- **Always enforce timeouts on both sides:** Never run an untimed `http.Server` or
  `io.Copy` on untrusted sockets; pair read/write deadlines or `http.ResponseController`
  deadlines with upstream context propagation so slowloris peers cannot exhaust file
  descriptors.
