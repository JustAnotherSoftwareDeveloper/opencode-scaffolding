# Observability And Logging

Correlate logs, metrics, and distributed traces across every coroutine suspension point
so production incidents stay diagnosable under concurrent load.

## Structured JSON Logging

- **Use `SLF4J 2.x` + `kotlin-logging-jvm` + Logback JSON output:** Emit structured
  JSON logs in production (`logstash-logback-encoder` or Spring Boot 4 native structured
  logging) with consistent fields (`timestamp`, `level`, `logger`, `message`, `traceId`,
  `spanId`, `service`, `error.stack_trace`) and human-readable console logs only in local
  development.
- **Single SLF4J binding hygiene:** Verify only one SLF4J backend (`logback-classic`) is
  on the runtime classpath and route JUL/JCL/Log4j bridges cleanly without circular bridge
  loops.
- **PII and secret redaction:** Never log authorization headers, bearer tokens, passwords,
  API keys, full credit card numbers, or raw request/response bodies containing user PII.
  Log stable opaque identifiers (`orderId`, `tenantId`, `correlationId`).

## OpenTelemetry And `MDCContext` Propagation

Coroutines switch threads across suspension boundaries — standard thread-local MDC and
tracing contexts break unless explicitly propagated:

- **SLF4J MDC across coroutines:** Add `org.jetbrains.kotlinx:kotlinx-coroutines-slf4j`
  and wrap coroutine scopes or Ktor `CallLogging` / `withContext` blocks with
  `MDCContext()` so `requestId` and `tenantId` follow every `suspend` call and `async`
  child.
- **OpenTelemetry trace context:** Add `io.opentelemetry:opentelemetry-extension-kotlin`
  and propagate `Context.current().asContextElement()` when bridging synchronous/callback
  boundaries into coroutines, or configure Ktor's OpenTelemetry server/client plugins
  (or Spring Boot 4's Micrometer Observation + OTel starter / Java agent).
- **W3C Trace Context:** Propagate `traceparent` / `tracestate` headers automatically on
  all outbound Ktor Client, Spring `RestClient`, and Kafka/outbox message headers.

## Metrics And Health Signals

- Export Prometheus/OTLP metrics via **Micrometer** (`ktor-server-metrics-micrometer` in
  Ktor 3, or Spring Boot Actuator + Micrometer) covering HTTP latency histograms, status
  codes, HikariCP pool saturation, JVM GC/memory, and worker queue lag.
- **Guard metric cardinality:** Never place unbounded IDs (`userId`, `orderId`, raw URL
  paths with path params) into metric tags — use normalized route templates (`/v1/orders/{id}`).
