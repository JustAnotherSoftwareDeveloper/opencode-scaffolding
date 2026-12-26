# Observability And Logging

Emit structured JSON logs to `stdout`, instrument services once via the **Micrometer
Observation API** + **OpenTelemetry**, and prevent classpath logging bridge loops.

## Structured JSON Logging (SLF4J 2.x + Logback)

- **Write structured JSON to `stdout` in containers:** Let the container runtime / log
  collector ship logs — avoid writing rotating log files inside ephemeral container
  filesystems.
- **Spring Boot 3.4+ / 4.0 native structured logging:** Enable structured JSON without
  extra third-party encoders via `logging.structured.format.console=ecs` (or `logstash` /
  `gelf`), keeping human-readable console logs only in local dev profiles. In brownfield
  or non-Spring Logback setups, use `logstash-logback-encoder`.
- **Emit semantic fields:** Use SLF4J 2.x fluent `addKeyValue(...)` alongside automatic
  `traceId`, `spanId`, `service.name`, `level`, and `logger` fields so observability
  backends index fields without fragile regex parsing.
- **Async logging caution:** When wrapping Logback appenders with `AsyncAppender` for
  high-throughput services, bound `queueSize` and configure `discardingThreshold` /
  shutdown flush explicitly so fatal crash logs are not dropped silently.

## SLF4J Single-Binding Rule And Bridge-Loop Prevention

Legacy Java estates mix Commons Logging (JCL), Log4j 1.x, Log4j 2.x, and `java.util.logging`
(JUL) across transitive dependencies. A misconfigured bridge causes an instant
`StackOverflowError` at startup:

- **Exactly one SLF4J provider/binding** may exist on the runtime classpath (typically
  `logback-classic` or `log4j-slf4j2-impl`).
- **Route legacy APIs *into* SLF4J** (`jcl-over-slf4j`, `log4j-over-slf4j`,
  `jul-to-slf4j`) while **excluding** the original implementations (`commons-logging`,
  `log4j:log4j`) and **never** co-locating the reverse binding (`slf4j-jcl`,
  `slf4j-log4j12`).
- Enforce clean exclusions via `maven-enforcer-plugin` `bannedDependencies` in `pom.xml`.

## Micrometer Observation And OpenTelemetry Java

- **Instrument once with Micrometer Observation:** In Spring Boot 4 / 3.5, Spring MVC,
  `RestClient`, Spring Data, and messaging integrate natively with Micrometer's
  `ObservationRegistry`, emitting both **Prometheus/OTLP metrics** and **distributed
  traces** from a single instrumentation hook.
- **OpenTelemetry Spring Boot Starter vs. Java Agent:**
  - **Spring Boot OTel Starter / Micrometer Tracing Bridge (`micrometer-tracing-bridge-otel`):**
    Clean, explicit, GraalVM Native Image compatible, zero bytecode-agent overhead, and
    aligns natively with Spring Actuator and virtual threads.
  - **OpenTelemetry Java Agent (`-javaagent:opentelemetry-javaagent.jar`):** Best for
    heterogeneous or legacy brownfield services where modifying application dependencies
    is infeasible and broad zero-code library auto-instrumentation is needed.
- **W3C propagation and Virtual Threads / MDC:** Propagate W3C `traceparent` headers across
  HTTP (`RestClient`) and message headers (Kafka/RabbitMQ). Enable **Micrometer Context
  Propagation** (`spring.reactor.context-propagation=auto` and task decorators on async
  executors) so `traceId`/`spanId` and MDC fields survive virtual-thread and executor hops
  without leaking across pooled threads.

## PII Redaction, Cardinality, And Continuous JFR

- **Metric cardinality discipline:** Never put unbounded values (`userId`, `orderId`, raw
  URLs with path IDs, email addresses) in Micrometer metric tags — unbounded cardinality
  exhausts Prometheus/OTLP memory. Keep high-cardinality IDs in structured logs and trace
  attributes only.
- **PII & secret redaction:** Scrub `Authorization`, `Cookie`, passwords, tokens, and
  regulated PII at the logger/masking converter level as defense-in-depth behind call-site
  hygiene.
- **Always-on production JFR:** Pair OTel traces/metrics with continuous JFR recordings
  (or Pyroscope/Async-Profiler) to diagnose GC, allocation, lock, and pinning hotspots in
  production.
