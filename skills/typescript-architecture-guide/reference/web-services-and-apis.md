# Web Services And APIs

Build thin, strictly validated, gracefully shutting-down HTTP services using **Hono on
`Bun.serve`** as the Bun-first greenfield default (portable to Node via
`@hono/node-server`), or **Fastify v5** for Node.js LTS-native services.

## Bun-First Default: Hono On `Bun.serve`

Hono uses Web Standard `Request`/`Response` primitives, supports Standard Schema (Zod v4
and Valibot), runs natively on `Bun.serve`, and adapts cleanly to Node.js via
`@hono/node-server`:

```ts
// src/api/app.ts
import { Hono } from "hono";
import { HTTPException } from "hono/http-exception";
import { zValidator } from "@hono/zod-validator";
import { z } from "zod";
import { CreateOrderInputSchema, InvoiceNotFoundError } from "../lib/billing/index.ts";
import type { AppContainer } from "../bootstrap.ts";

export function createHttpApp(container: AppContainer) {
  const app = new Hono();

  app.get("/healthz", (c) => c.json({ status: "ok" }));
  app.get("/readyz", async (c) => {
    const ready = await container.checkReadiness();
    return c.json({ status: ready ? "ready" : "not_ready" }, ready ? 200 : 503);
  });

  const routes = app.post(
    "/v1/orders",
    zValidator("json", CreateOrderInputSchema, (result, c) => {
      if (!result.success) {
        return c.json(
          {
            type: "https://api.example.com/problems/validation-error",
            title: "Validation Failed",
            status: 422,
            errors: z.flattenError(result.error),
          },
          422,
          { "content-type": "application/problem+json" },
        );
      }
    }),
    async (c) => {
      const input = c.req.valid("json");
      const order = await container.billingService.createOrder(input);
      return c.json({ data: order }, 201);
    },
  );

  app.onError((err, c) => {
    if (err instanceof HTTPException) {
      return c.json({ type: "about:blank", title: err.message, status: err.status }, err.status, {
        "content-type": "application/problem+json",
      });
    }
    if (err instanceof InvoiceNotFoundError) {
      return c.json({ type: "about:blank", title: err.message, status: 404 }, 404, {
        "content-type": "application/problem+json",
      });
    }
    container.logger.error({ err }, "unhandled HTTP error");
    return c.json({ type: "about:blank", title: "Internal Server Error", status: 500 }, 500, {
      "content-type": "application/problem+json",
    });
  });

  return { app, routes };
}
```

- **Hono RPC note:** When sharing typed clients via `hc<AppType>()`, chain route
  definitions (`app.get(...).post(...)`) or mount sub-apps via `.route()` and export
  `type AppType = typeof routes`; ensure `"strict": true` on both server and client.

### `Bun.serve` Production Entrypoint And Shutdown Order

```ts
// src/api/server.ts
const server = Bun.serve({
  port: config.port,
  development: false, // disable dev/hot-reload overhead in production
  idleTimeout: 30,    // reclaim idle keep-alive sockets (seconds)
  fetch: app.fetch,
});

let shuttingDown = false;
async function shutdown(signal: string): Promise<void> {
  if (shuttingDown) return;
  shuttingDown = true;
  container.logger.info({ signal }, "draining HTTP server");

  const killer = setTimeout(() => process.exit(1), 20_000);
  killer.unref();

  await server.stop();       // 1. stop accepting, drain in-flight requests, drop idle sockets
  await container.close();   // 2. close DB/Redis pools ONLY after HTTP drain completes
  clearTimeout(killer);
  process.exitCode = 0;
}

process.once("SIGTERM", () => void shutdown("SIGTERM"));
process.once("SIGINT", () => void shutdown("SIGINT"));
```

## Node.js LTS Alternative: Fastify v5

For Node.js LTS services needing high-throughput JSON Schema serialization
(`fast-json-stringify`) and strict plugin encapsulation:

- **Use Fastify's encapsulated plugin DAG:** Standard `fastify.register()` scopes hooks,
  decorators, and error handlers to one route subtree (e.g., auth middleware only on
  `/v1/admin/*`). Wrap shared infrastructure plugins (DB pool, telemetry) with
  `fastify-plugin` (`fp(..., { fastify: "5.x" })`) when intentionally sharing decorators
  globally.
- **Fastify v5 split type providers:** Fastify v5 splits validation (`ValidatorSchema`)
  and serialization (`SerializerSchema`). Attach `@fastify/type-provider-typebox` or
  `fastify-type-provider-zod` at root or scoped plugin level so request params/query/body
  and response schemas stay end-to-end typed.
- **Register teardown inside `onClose` hooks:** Every plugin opening a DB/Redis/HTTP
  client must register `fastify.addHook("onClose", async () => { await client.close(); })`.
  `fastify.close()` runs `preClose` → drains active HTTP connections → runs `onClose`.
- **Tune Node HTTP keep-alive timeouts behind load balancers:** Set
  `server.keepAliveTimeout` **higher** than your ALB/Ingress idle timeout (e.g., `65_000`
  ms vs. 60s ALB) and `server.headersTimeout` higher than `keepAliveTimeout` (`66_000` ms)
  to eliminate `502` / `ECONNRESET` socket-reuse races.

## API Standards Across Frameworks

- **RFC 9457 Problem Details (`application/problem+json`):** Return consistent
  `{ type, title, status, detail?, instance? }` payloads and never leak stack traces or
  raw SQL/validator internals in 5xx responses.
- **Separate `/healthz` (liveness) and `/readyz` (readiness):** `/healthz` checks only
  that the event loop responds (no DB calls — avoids cascading restarts); `/readyz`
  verifies critical dependencies (DB/Redis) with a tight timeout and flips to `503` when
  draining.
- **Prefer cursor (keyset) pagination** over `OFFSET` for large or mutating lists, and
  enforce explicit maximum page sizes and request body size limits at the HTTP edge.
