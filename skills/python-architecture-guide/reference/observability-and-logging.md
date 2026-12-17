# Observability And Logging

Enterprise observability pipeline combining `structlog`, non-blocking `QueueHandler` /
`QueueListener`, OpenTelemetry trace correlation, `contextvars`, and 12-factor structured
JSON output.

## Explicit Logging Requirements

### Mandatory Context Per-Unit-Of-Work

Every HTTP request, background job, or CLI invocation must produce exactly **one canonical
INFO log line** at completion. That line must carry these fields, grouped by context:

- **Always-present fields:** `event` (literal `snake_case` event name), `timestamp`
  (`structlog.processors.TimeStamper(fmt="iso", utc=True)`), `level`
  (`structlog.processors.add_log_level`), `logger`
  (`structlog.stdlib.add_logger_name`), `duration_ms` (computed at request end), and
  `outcome` (`"success"` or `"failure"`).
- **HTTP-only fields:** `request_id` (`structlog.contextvars.bind_contextvars()` at
  request start), `method` (HTTP request), `path` (HTTP request), `status_code` (HTTP
  response), and `client_ip` (HTTP request; respect `X-Forwarded-For` if trusted).
- **Auth-context fields (when authenticated):** `user_id` and `tenant_id`.
- **Background-job fields:** `job_id`, `job_type`, and `attempt_number` from queue/worker
  context.
- **OTel-correlation fields (when OpenTelemetry is active):** `trace_id` and `span_id`
  from the current span.

Supplementary events (validation failures on individual fields, cache hits, retry
decisions) log at `DEBUG` level so production dashboards stay low-noise.

### Event Naming Convention

The `event` field uses the event naming conventions owned by the style guide:
`python-style-guide -> reference/async-and-logging-idioms.md`. This file owns only the
field schema.

### Log Level Definition

This file defers the canonical log-level selection rubric to
`python-style-guide -> reference/async-and-logging-idioms.md`. Production services log at
`INFO` (Python's default level is `WARNING`).

### Secrets And PII Redaction

**At the processor level (defense-in-depth):** Configure the custom redaction processor
shown in the pipeline sample below to replace values for the centralized `REDACTED_KEYS`
set with `[REDACTED]`. The `redact_sensitive_fields` processor and the `REDACTED_KEYS` set
are custom code; structlog documents custom processors, not a general first-party
key-name redaction processor.

**Exception dict tracebacks can still leak locals:**
`structlog.processors.dict_tracebacks` can include local variables in rendered tracebacks.
Pass `show_locals=False` or subclass `ExceptionDictTransformer` to suppress or mask
sensitive locals. Even with locals removed, sensitive values can still appear in exception
strings, so redaction does not guarantee full removal.

**At the code level:** `python-style-guide -> reference/async-and-logging-idioms.md`
owns the call-site secrets rules. The processor-specific fact: calling
`.get_secret_value()` and passing the result to a log call bypasses processor-level
redaction — audit every unwrap site.

### Log Sampling For High-Volume Events

For events that fire at rates exceeding ~100/second (polling loops, per-record
processing in tight loops), apply sampling to prevent log flood:

```python
import random


_SAMPLE_RATE: float = 0.01  # log 1% of events


def _should_sample() -> bool:
    return random.random() < _SAMPLE_RATE


# In the hot path:
if _should_sample():
    logger.debug("processed_record", record_id=record.id, batch_position=idx)
```

Sampling is a custom helper/processor pattern; structlog documents custom processors that
raise `structlog.DropEvent` to drop an event, not a first-party probabilistic sampler.
Use a custom `DropEvent` processor for processor-level filtering when the sampling
decision can be made from the event dict alone.

---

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


REDACTED_KEYS: frozenset[str] = frozenset({
    "password", "authorization", "api_key", "token", "secret",
    "credit_card", "credit_card_number", "cvv", "ssn", "passport",
    "access_key", "private_key", "session_token", "refresh_token",
})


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

### Per-Request Context Binding (FastAPI Middleware)

Bind request-scoped context once in middleware so every downstream log call automatically
carries `request_id`, `user_id`, and `tenant_id`:

```python
import uuid

import structlog
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class LoggingContextMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        # Guard non-HTTP scopes so lifespan/websocket handshakes stay untouched.
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=str(uuid.uuid4()),
            client_ip=(scope.get("client") or ("unknown",))[0],
            method=scope["method"],
            path=scope["path"],
        )

        async def send_with_status(message: Message) -> None:
            if message["type"] == "http.response.start":
                structlog.contextvars.bind_contextvars(
                    status_code=message["status"],
                )
            await send(message)

        try:
            await self.app(scope, receive, send_with_status)
        finally:
            structlog.contextvars.clear_contextvars()
```

`BaseHTTPMiddleware` runs the inner app inside a separate task/context frame —
contextvars mutations set during or after `call_next` vanish before reaching outer
middleware — and its stream wrapping can break `StreamingResponse`. See
[Web Services And APIs](web-services-and-apis.md) for the full pure-ASGI rationale.

Contextvars do not cross every concurrency boundary. Starlette/FastAPI sync/async hybrid
apps do not share contextvars between synchronous and asynchronous paths — values bound in
a synchronous context do not appear in async logs and vice versa. Worker threads have
separate context; pass `get_contextvars()` into the thread and re-bind it there.

---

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
- **`pytest` `caplog` interaction:** See
  `python-style-guide -> reference/async-and-logging-idioms.md` for pytest structured-log
  capture.
- **`structlog` native loggers are faster but isolate you:** Using
  `structlog.WriteLoggerFactory` or `structlog.PrintLoggerFactory` bypasses stdlib entirely,
  which is faster but means third-party library logs (SQLAlchemy, httpx, boto3) will not
  pass through the same pipeline unless you also configure stdlib `logging` via
  `ProcessorFormatter`. For most applications, bridging through stdlib is the safer default.
