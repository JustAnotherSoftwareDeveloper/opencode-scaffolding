# Observability And Logging

Instrument Enterprise Go services with structured `log/slog` JSON logs, OpenTelemetry
OTLP traces and metrics, low-cardinality Prometheus/OTel labels, and decoupled health
probes.

For code-level `*slog.Logger` injection, `LogAttrs` allocation discipline, and
`slog.LogValuer` secret redaction, load `go-style-guide` and consult
`go-style-guide -> reference/logging-and-godoc.md`.

## Structured JSON Logging Pipeline (`log/slog`)

Configure one root `*slog.Logger` at the composition root and flow enriched child
loggers downward:

- **Environment-matched handler:** Emit JSON (`slog.NewJSONHandler(os.Stderr, opts)`)
  in containerized services for machine ingestion and human-readable text
  (`slog.NewTextHandler`) for local development or CLI diagnostics.
- **Attach static service identity once:** Create the base logger with
  `logger.With("service", cfg.ServiceName, "version", buildVersion, "env", cfg.Env)`
  at startup so every log record carries deployment provenance.
- **Correlate logs with traces:** Extract `trace_id` and `span_id` from
  `trace.SpanContextFromContext(ctx)` (alongside `request_id`) in HTTP/ConnectRPC
  middleware or a thin `slog.Handler` wrapper so logs jump directly to distributed
  traces in observability backends.
- **Dynamic log levels without restarts:** Pass a `*slog.LevelVar` in
  `slog.HandlerOptions{Level: levelVar}` so operators can adjust verbosity safely when
  required without restarting pods.

## OpenTelemetry Tracing And Context Propagation

Standardize distributed tracing on **`go.opentelemetry.io/otel`** exporting via OTLP
(`otlpgrpc` or `otlphttp`) to an OpenTelemetry Collector:

- **Initialize once at startup, flush on shutdown:** Construct `sdktrace.TracerProvider`
  with `sdktrace.WithBatcher(exporter)` and explicit `resource.New` attributes
  (`service.name`, `service.version`), register it via `otel.SetTracerProvider`, and
  register W3C propagators:

```go
otel.SetTextMapPropagator(propagation.NewCompositeTextMapPropagator(
	propagation.TraceContext{},
	propagation.Baggage{},
))
```

- **Instrument every network hop:** Wrap HTTP routers and outbound transports with
  `otelhttp`, attach `otelconnect` interceptors to `connectrpc.com/connect/v2` servers
  and clients, and attach a `pgx.QueryTracer` (such as `otelpgx`) on `pgxpool.Config`
  so database latency appears inside the parent request span.
- **Flush cleanly on exit:** Call `tp.Shutdown(flushCtx)` with a bounded timeout during
  graceful shutdown so trailing error spans are exported before process termination.

## Metrics Architecture And Cardinality Discipline

Use OpenTelemetry Metrics (`go.opentelemetry.io/otel/metric`) or Prometheus
`github.com/prometheus/client_golang` consistently across the service:

- **Isolate `/metrics` on an internal listener:** Serve Prometheus `/metrics` (and any
  internal diagnostic endpoints) on a dedicated internal port (`:9090` bound to pod or
  loopback interfaces), never on the public internet-facing `chi/v5` router.
- **Measure RED plus saturation:** Track HTTP/RPC request rate, error rate, and
  latency histograms (with explicit buckets aligned to SLO targets), background queue
  depth/lag, and `pgxpool.Stat()` gauges (`AcquiredConns`, `IdleConns`,
  `EmptyAcquireCount`, `AcquireDuration`).
- **Protect label cardinality strictly:** Never place unbounded values (`user_id`,
  `order_id`, IP addresses, raw `r.URL.Path`) into metric labels. Record the matched
  route template via `chi.RouteContext(ctx).RoutePattern()` (for example,
  `/v1/orders/{orderID}`) and coarse status classes (`2xx`, `4xx`, `5xx`).

## Health, Readiness, And Startup Probes

Decouple liveness from readiness so transient downstream outages never trigger
cascading restart loops:

- **`/livez` (Liveness):** Confirm only that the process event loop is responsive and
  not deadlocked. Never check PostgreSQL, Redis, or external APIs inside `/livez`—a
  brief database failover would otherwise cause Kubernetes to kill every application
  pod simultaneously.
- **`/readyz` (Readiness):** Verify critical local readiness (such as `pool.Ping` with
  a short timeout <= 1s) and check an `atomic.Bool` draining flag flipped immediately
  upon `SIGTERM` so load balancers stop routing traffic while in-flight requests drain.
- **`/startupz` (Optional startup probe):** Use when warming caches or loading large
  read-only reference datasets at boot so slow cold starts do not trip liveness checks.
