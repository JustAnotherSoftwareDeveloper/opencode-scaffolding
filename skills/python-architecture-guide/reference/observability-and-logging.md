# Observability And Logging

Enterprise observability pipeline combining `structlog`, non-blocking `QueueHandler` /
`QueueListener`, OpenTelemetry trace correlation, `contextvars`, and 12-factor structured
JSON output.

## Production Logging Architecture (Async-Safe + OTel Correlated)

In high-throughput async services (FastAPI, Litestar, async workers), writing logs
synchronously to disk or over the network stalls the event loop. Decouple emission from I/O
with a three-stage pipeline:

1. **Hot path (`structlog` + OTel processor):** Application code emits structured events
   via `structlog`. Shared processors merge `structlog.contextvars` (request/tenant IDs)
   and inject active OpenTelemetry `trace_id` and `span_id`.
2. **Non-blocking queue boundary (`QueueHandler`):** Stdlib `logging` hands records to a
   bounded `queue.Queue(maxsize=50_000)` in constant time.
3. **Background thread (`QueueListener`):** A dedicated daemon thread formats records into
   single-line JSON (including single-line serialized tracebacks so log aggregators never
   split stack traces into 30 separate log entries) and writes to `sys.stdout` for
   container log shippers (Fluent Bit, Vector, Datadog Agent), or renders colored console
   output during local TTY development.

```python
import json
import logging
import queue
import sys
from logging.handlers import QueueHandler, QueueListener
from typing import Any

import structlog
from opentelemetry import trace


class NonBlockingQueueHandler(QueueHandler):
    """Drop log records rather than blocking the event loop when the queue is full."""

    def enqueue(self, record: logging.LogRecord) -> None:
        try:
            self.queue.put_nowait(record)
        except queue.Full:
            pass  # Prefer application availability over blocking on a stalled log sink


def add_otel_context(
    _logger: Any, _method_name: str, event_dict: structlog.typing.EventDict
) -> structlog.typing.EventDict:
    span = trace.get_current_span()
    if span.is_recording():
        ctx = span.get_span_context()
        event_dict["trace_id"] = format(ctx.trace_id, "032x")
        event_dict["span_id"] = format(ctx.span_id, "016x")
    return event_dict


REDACTED_KEYS = frozenset({"password", "authorization", "api_key", "token", "secret"})


def redact_sensitive_fields(
    _logger: Any, _method_name: str, event_dict: structlog.typing.EventDict
) -> structlog.typing.EventDict:
    for key in list(event_dict):
        if key.lower() in REDACTED_KEYS:
            event_dict[key] = "[REDACTED]"
    return event_dict


def configure_logging(*, json_logs: bool = True, level: int = logging.INFO) -> QueueListener:
    shared_processors: list[structlog.typing.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        add_otel_context,
        redact_sensitive_fields,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    structlog.configure(
        processors=[*shared_processors, structlog.stdlib.ProcessorFormatter.wrap_for_stdlib],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    renderer: structlog.typing.Processor = (
        structlog.processors.JSONRenderer(serializer=json.dumps)
        if json_logs
        else structlog.dev.ConsoleRenderer()
    )
    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=[structlog.stdlib.ProcessorFormatter.remove_processors_meta, renderer],
    )

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)

    log_queue: queue.Queue[logging.LogRecord] = queue.Queue(maxsize=50_000)
    listener = QueueListener(log_queue, stream_handler, respect_handler_level=True)
    listener.start()

    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(level)
    root.addHandler(NonBlockingQueueHandler(log_queue))
    return listener
```

Always call `listener.stop()` inside your FastAPI `lifespan` `finally:` block or worker
shutdown hook so buffered records flush cleanly before process exit.

## OpenTelemetry Distributed Tracing

- Configure `TracerProvider(resource=Resource.create({"service.name": ...}))` with
  `BatchSpanProcessor(OTLPSpanExporter())` once in the composition root (`lifespan`), and
  flush via `provider.shutdown()` on exit.
- **Cross-service and queue propagation:** `httpx`/FastAPI auto-instrumentation handles
  HTTP `traceparent` headers automatically, but **message queues do not** — explicitly
  inject W3C context into job headers with `TraceContextTextMapPropagator().inject(carrier)`
  on enqueue and `.extract(carrier)` inside the worker consumer.

## Non-Obvious Stdlib `logging` Gotchas

- **Propagation bypasses ancestor logger levels and filters:** Once a child logger accepts
  a record, `propagate=True` (default) passes that `LogRecord` straight to ancestor
  **handlers**, skipping ancestor logger levels and logger filters. Setting a level on a
  parent logger does not mute a more verbose child logger; set levels on the child logger
  or on the handler.
- **Duplicate log lines:** Attaching a `StreamHandler` to both a child logger and the root
  logger while `propagate=True` emits every event twice. Attach output handlers only at the
  root logger (or explicitly set `logger.propagate = False` on isolated loggers).
- **`NullHandler` vs. `lastResort`:** Libraries attach `logging.NullHandler()` to their
  package logger so unconfigured applications do not emit noisy `WARNING` fallback output
  via `logging.lastResort`. `NullHandler` suppresses `lastResort` without blocking normal
  propagation once the application configures root handlers.
- **`fileConfig(disable_existing_loggers=True)` trap:** Default `fileConfig` disables
  every library logger imported before logging configuration ran. Always use `dictConfig`
  with `"disable_existing_loggers": False` or programmatic root configuration.
- **`extra={...}` key collisions:** Passing built-in `LogRecord` attribute names
  (`message`, `asctime`, `name`, `args`, `lineno`, `module`) in stdlib `extra=` raises
  `KeyError` at runtime.
- **`pytest` `caplog` interaction:** `caplog` hooks into stdlib root propagation. If a
  logger sets `propagate=False` or uses `structlog.PrintLoggerFactory()` bypassing stdlib,
  `caplog` captures nothing — test structured logs via `structlog.testing.capture_logs()`
  or keep `structlog` bridged through stdlib.
