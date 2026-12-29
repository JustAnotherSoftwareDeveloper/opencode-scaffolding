# HTTP And RPC APIs

Standardize greenfield Enterprise Go APIs on **`github.com/go-chi/chi/v5`** (`v5.5+`)
unconditionally for HTTP services and **`connectrpc.com/connect/v2`** for typed RPCs,
built on standard `net/http`, `encoding/json/v2`, RFC 9457 Problem Details, and strict
transport timeouts.

For `buf` configuration, linting, breaking-change detection, and ConnectRPC stub
generation, load `go-tooling-guide` and consult
`go-tooling-guide -> reference/codegen-sqlc-buf-and-kubebuilder.md`. For in-process
`chi/v5` and ConnectRPC v2 test harnesses, load `go-testing-guide` and consult
`go-testing-guide -> reference/enterprise-http-rpc-db-and-cli-testing.md`.

## Greenfield HTTP Routing With `chi/v5`

Lock **`github.com/go-chi/chi/v5`** (`v5.5+`) unconditionally across all greenfield
HTTP services—even small services—so route grouping, path parameters, and middleware
composition stay uniform across repositories with zero third-party dependencies and
100% `net/http.Handler` compatibility:

```go
func NewRouter(orders OrderService, auth Middleware, logger *slog.Logger) http.Handler {
	r := chi.NewRouter()
	r.Use(middleware.RequestID)
	// Enable middleware.RealIP only behind a trusted reverse proxy/ingress that strips
	// client-supplied X-Forwarded-For / X-Real-IP headers.
	r.Use(middleware.RealIP)
	r.Use(requestLogger(logger))
	r.Use(middleware.Recoverer)
	r.Use(middleware.Timeout(15 * time.Second))

	r.Get("/livez", handleLiveness)
	r.Get("/readyz", handleReadiness(orders))

	r.Route("/v1", func(r chi.Router) {
		r.Use(auth)
		r.Route("/orders", func(r chi.Router) {
			r.Post("/", createOrderHandler(orders))
			r.Get("/{orderID}", getOrderHandler(orders))
		})
	})
	return r
}
```

- **Keep middleware order deliberate:** Place `RequestID` (and `RealIP`, only when the
  listener sits behind a trusted proxy/ingress that strips spoofable `X-Forwarded-For`
  headers) first so logging and panic recovery capture correlation metadata; place
  `Recoverer` before domain handlers; enforce body limits and authentication inside
  scoped `r.Route` or `r.Group` blocks rather than globally blocking health endpoints.
- **API lifecycle signals (`chi/v5` `v5.5+`):** Use `chi`'s RFC 9745 `Deprecation`
  header middleware when sunsetting versioned routes and preserve consistent
  `chi.RouteContext(ctx).RoutePattern()` extraction for telemetry cardinality safety.

## Strict `http.Server` And `http.Client` Timeouts

Never expose a zero-value `http.Server` or make outbound calls with
`http.DefaultClient` (both default to infinite timeouts and allow slowloris or hung
upstream sockets to exhaust goroutines and file descriptors):

```go
srv := &http.Server{
	Addr:              cfg.HTTPAddr,
	Handler:           router,
	ReadHeaderTimeout: 5 * time.Second,
	ReadTimeout:       15 * time.Second,
	WriteTimeout:      30 * time.Second,
	IdleTimeout:       60 * time.Second,
	MaxHeaderBytes:    1 << 20, // 1 MiB
}
```

- **Streaming endpoints:** When an endpoint serves long-lived SSE or bidirectional
  streams, set `WriteTimeout: 0` on the server and enforce per-handler deadlines via
  `http.ResponseController.SetWriteDeadline` and request contexts instead.
- **Bound every request body:** Wrap untrusted request bodies with
  `r.Body = http.MaxBytesReader(w, r.Body, 1<<20)` before decoding JSON to prevent
  memory exhaustion.
- **Dedicated outbound `*http.Client`:** Clone `http.DefaultTransport.(*http.Transport)`
  and configure `MaxIdleConns`, `MaxIdleConnsPerHost`, `IdleConnTimeout`,
  `TLSHandshakeTimeout`, and `ResponseHeaderTimeout`. Prefer per-request
  `context.WithTimeout` over a single coarse `Client.Timeout` so retries and streaming
  responses can set tailored budgets.

## JSON Ingress And RFC 9457 Problem Details

- **Strict JSON decoding:** On Go 1.27+, decode untrusted HTTP request DTOs with
  `encoding/json/v2` and `json.RejectUnknownMembers(true)` so unknown fields, invalid
  UTF-8, and duplicate object keys fail fast with `400 Bad Request`. See
  `go-style-guide -> reference/data-modeling-and-boundaries.md` for `encoding/json/v2`
  vs. v1 DTO boundary idioms.
- **RFC 9457 (`application/problem+json`) error contracts:** Return consistent,
  machine-parseable error payloads across every HTTP handler:

```go
type ProblemDetail struct {
	Type     string            `json:"type"`
	Title    string            `json:"title"`
	Status   int               `json:"status"`
	Detail   string            `json:"detail,omitzero"`
	Instance string            `json:"instance,omitzero"`
	Errors   []FieldValidation `json:"errors,omitzero"`
}
```

- Set `Content-Type: application/problem+json` explicitly. Map domain sentinel errors
  (`ErrNotFound` -> `404`, `ErrConflict` -> `409`, `ErrValidation` -> `422`) in one
  shared error-writer helper, and never leak internal SQL errors, Go type names, or
  stack traces in `detail`.

## Typed RPC With `connectrpc.com/connect/v2`

Use **`connectrpc.com/connect/v2`** for greenfield service-to-service and browser-facing
RPC APIs. One standard `net/http` server simultaneously speaks Connect (HTTP/1.1 or
HTTP/2 JSON/Protobuf), gRPC, and gRPC-Web with idiomatic Go handlers:

- **Mount on standard `net/http`:** Mount generated handlers via `connecthttp.Mount`
  (or `mux.Handle(orderv1connect.NewOrderServiceHandler(svc, opts...))`) so HTTP
  routes, health probes, and RPC endpoints share one listener and graceful shutdown
  lifecycle.
- **Validate at the RPC boundary:** Wire **`connectrpc.com/validate/v2`**
  (`protovalidate`) as a server interceptor so malformed protobuf messages are rejected
  with `connect.CodeInvalidArgument` before reaching domain logic.
- **Native `http.Protocols` h2c (`Go 1.24+`):** Enable unencrypted HTTP/2 (`h2c`) for
  internal gRPC/Connect streaming behind a TLS-terminating ingress or service mesh
  directly on `http.Server` without third-party `h2c` wrappers:

```go
var protocols http.Protocols
protocols.SetHTTP1(true)
protocols.SetUnencryptedHTTP2(true)

srv := &http.Server{
	Addr:              cfg.RPCAddr,
	Handler:           mux,
	Protocols:         &protocols,
	ReadHeaderTimeout: 5 * time.Second,
}
```

## Brownfield Framework And Protocol Parity

Preserve an existing repository's HTTP or RPC framework unless migration is explicitly
requested:

- **Stdlib `net/http.ServeMux` (Go 1.22+):** Supports method matching, `{id}` path
  parameters, `r.PathValue("id")`, and automatic `405` responses; keep it in brownfield
  services that already organize routes cleanly around it.
- **`Gin` and `Echo`:** Keep existing route groups, middleware, and binders; still
  enforce `http.Server` timeouts, body limits, RFC 9457 error consistency, and
  separation between transport DTOs and domain structs.
- **`Fiber`:** Built on `fasthttp` rather than `net/http`—do not mix `net/http`
  middleware directly, and copy request-scoped strings/bytes before retaining them past
  the handler return because `fasthttp` reuses buffers across requests.
- **`google.golang.org/grpc`:** Preserve existing `grpc.Server` services, interceptors,
  and health services (`grpc_health_v1`); enforce `keepalive.ServerParameters`,
  `MaxRecvMsgSize`, and `GracefulStop()` during shutdown.
