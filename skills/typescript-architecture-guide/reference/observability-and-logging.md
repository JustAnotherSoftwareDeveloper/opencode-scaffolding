# Observability And Logging

Emit fast, redacted JSON logs to `stdout` correlated with OpenTelemetry distributed
traces, while accounting for critical Bun vs. Node.js instrumentation differences.

## Production Pino Logging Configuration

Write structured JSON directly to `stdout` so container runtimes and log shippers
(Fluent Bit, Vector, OTel Collector) ingest logs without regex parsing:

- **Never enable `pino-pretty` in production:** Pretty-printing parses and colorizes JSON
  on the hot path and severely degrades throughput. Keep `pino-pretty` local-dev only.
- **Buffer writes for high throughput and flush on shutdown:** Use
  `pino.destination({ minLength: 4096, sync: false })` on high-traffic services and call
  `logger.flush()` during graceful shutdown (`SIGTERM`/`beforeExit`).
- **Configure root-level PII/secret redaction:** Strip credentials, tokens, cookies, and
  passwords centrally so no downstream caller can leak them accidentally:

```ts
import pino from "pino";
import { context, trace } from "@opentelemetry/api";
import { requestContext } from "./request-context.ts";

export function createLogger(level: string) {
  return pino({
    level,
    redact: {
      paths: [
        "password",
        "*.password",
        "token",
        "*.token",
        "req.headers.authorization",
        "req.headers.cookie",
        "creditCard",
      ],
      censor: "[REDACTED]",
    },
    mixin() {
      const store = requestContext.getStore();
      const span = trace.getSpan(context.active());
      const spanCtx = span?.spanContext();
      return {
        ...(store ? { requestId: store.requestId, tenantId: store.tenantId } : {}),
        ...(spanCtx
          ? {
              trace_id: spanCtx.traceId,
              span_id: spanCtx.spanId,
              trace_flags: `0${spanCtx.traceFlags.toString(16)}`,
            }
          : {}),
      };
    },
  });
}
```

## OpenTelemetry On Bun vs. Node.js LTS

Auto-instrumentation behaves very differently between Bun and Node.js — treat them
separately:

- **Bun (programmatic initialization + explicit middleware spans + sync Pino `mixin`):**
  - OpenTelemetry's Node auto-instrumentation relies on `require-in-the-middle` and
    `import-in-the-middle` loader hooks (`--import`/`--require`), which frequently fail
    silently under Bun's native module loader — and `Bun.serve` does not go through
    `node:http`.
  - Initialize `NodeSDK` (or `BasicTracerProvider` + `OTLPTraceExporter`) **explicitly at
    the very top of your entrypoint** before importing routes/DB modules, instrument
    HTTP/DB boundaries explicitly (e.g., Hono OTel middleware extracting W3C
    `traceparent`), and use the **synchronous Pino `mixin()`** above rather than
    worker-thread `pino-opentelemetry-transport` (which can detach context on Bun).
  - Verify trace continuity in integration tests (assert `traceparent` propagation and
    non-empty `trace_id` on log records) rather than assuming spans are emitted.
- **Node.js 22/24 LTS:**
  - Load `@opentelemetry/auto-instrumentations-node/register` (or your `instrumentation.ts`)
    before application code via `node --import ./dist/instrumentation.js dist/server.js`.
  - Under OpenTelemetry JS SDK 3.x, `AsyncLocalStorageContextManager` is the standard
    context manager (`AsyncHooksContextManager` was removed).
  - Optionally ship OTLP logs via `pino-opentelemetry-transport`, or emit JSON to `stdout`
    with `trace_id`/`span_id` and let the cluster OTel Collector ship both.

## Diagnostic Surface & `console` FD Quirks

- **Do not assume identical `console` FD routing across Node and Bun:** `console.trace`
  and `console.timeEnd` routing and `process.stdout.write` monkey-patching behave
  differently between Node and Bun (`process.stdout.write` spies do not intercept Bun's
  native `console.log` output). Inject a `Logger` / `CliIo` abstraction instead of
  patching globals.
- **Emit cardinal-safe metrics:** Never put unbounded values (`userId`, `requestId`, full
  URL path with IDs) in OpenTelemetry metric attributes/labels — use route templates
  (`/v1/orders/:id`), HTTP status classes, and bounded error codes.
