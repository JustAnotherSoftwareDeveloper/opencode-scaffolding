---
name: typescript-architecture-guide
description: "Use as passive guidance for enterprise TypeScript system architecture on Bun and Node.js: src/lib/<capability>/ layout, clig.dev CLIs, Hono on Bun.serve and Fastify v5 web services, Drizzle/PostgreSQL migrations, BullMQ workers, runtime/concurrency, Pino + OpenTelemetry, OWASP security, and multi-stage Dockerfiles."
selection:
  role: reference
  tags:
    actions: [architect TypeScript system, design Bun service, design Node service, design TypeScript CLI, containerize TypeScript app]
    inputs: [TypeScript architecture requirements, service or CLI design, container requirements]
    outputs: [enterprise TypeScript architecture guidance]
    topics: [TypeScript architecture, Bun, Node.js, Hono, Fastify, Drizzle, BullMQ, Docker, OpenTelemetry, security]
    environments: [TypeScript application, Bun service, Node.js service, TypeScript CLI, npm library, Docker]
    constraints: [passive reference, TypeScript-only scope, preserve existing brownfield architecture unless migrating]
  use_when:
    - "designing TypeScript project layout, CLIs, web services, DB migrations, workers, observability, security, or Dockerfiles"
  not_for:
    - "code-level TypeScript syntax, unions, typing idioms, or unit-test craft (use typescript-style-guide)"
    - "Bun, pnpm, tsconfig, Biome, ESLint, or npm build/publishing commands (use typescript-tooling-guide)"
    - "high-level test pyramid, Testcontainers, MSW, or coverage strategy (use typescript-testing-guide)"
  supports: [enterprise-typescript-writer]
class: documentation
---

# Enterprise TypeScript Architecture Guide

Passive architectural reference for designing production-grade TypeScript applications,
CLIs, web services, background workers, libraries, and containers — **Bun-first** for
greenfield systems with first-class **Node.js 22/24 LTS** support.

In brownfield repositories, preserve the existing directory layout, runtime, framework,
and deployment conventions unless refactoring or migration is explicitly authorized.

## Reference Files

- [Project Layout And Composition](reference/project-layout-and-composition.md) — Default
  `src/lib/<capability>/` + `src/lib/shared/` + thin adapters (`src/cli/`, `src/api/`,
  `src/workers/`), publishable library boundaries (`src/index.ts` + explicit `exports`),
  port/adapter interfaces, single Composition Root (`bootstrap.ts`), and workspaces.
- [CLI Architecture](reference/cli-architecture.md) — Enterprise `clig.dev`-aligned CLIs
  (`cleye`, `node:util` `parseArgs`, `commander`), thin `src/cli/` adapters exporting
  testable `run*()` guarded by `if (import.meta.main)`, Bun `--` forwarding, `stdout` vs.
  `stderr` purity, `process.exitCode`, `EPIPE`, `NO_COLOR`/TTY, and `bun build --compile`.
- [Web Services And APIs](reference/web-services-and-apis.md) — Bun-first Hono on
  `Bun.serve` (`development: false`, `idleTimeout`, `server.stop()` drain, Zod/Standard
  Schema validation, `HTTPException`/`app.onError`, Hono RPC) and Node LTS Fastify v5
  (encapsulation, `fastify-plugin`, split type providers, `preClose`/`onClose`, LB
  `keepAliveTimeout`/`headersTimeout`), RFC 9457 errors, `/healthz`/`/readyz`, pagination.
- [Databases And Migrations](reference/databases-and-migrations.md) — PostgreSQL pooling
  (`postgres` on Bun, `pg.Pool` on Node, PgBouncer transaction-mode caveats), Drizzle ORM
  (`db.transaction`, `drizzle-kit generate` + committed SQL + programmatic `migrate()` —
  never `push` in prod), Prisma notes, Repository/UoW boundaries, and zero-downtime
  PostgreSQL migrations (`lock_timeout`, `CREATE INDEX CONCURRENTLY`, Expand-Contract).
- [Background Workers And Resilience](reference/background-workers-and-resilience.md) —
  BullMQ production patterns (`maxRetriesPerRequest: null`, `jobId` deduplication + atomic
  idempotency, stalled-job monitoring & sandboxed processors, bounded `worker.close()` on
  `SIGTERM`), Transactional Outbox, pooled `fetch`/`undici` `Agent` with `AbortSignal`,
  backoff + jitter, bounded caches, and DLQs.
- [Concurrency And Runtime Mechanics](reference/concurrency-and-runtime-mechanics.md) —
  Bun vs. Node.js 22/24 LTS runtime internals: native TypeScript execution vs. Node type
  stripping, event-loop lag (`monitorEventLoopDelay`), Web Workers vs. `worker_threads`/
  piscina, `AsyncLocalStorage` (Bun cloning overhead vs. Node 24 `AsyncContextFrame`),
  `require(esm)`, `diagnostics_channel`, and runtime vs. package-manager separation.
- [Observability And Logging](reference/observability-and-logging.md) — Production Pino
  JSON to `stdout`, path-based PII `redact`, synchronous Pino `mixin()` for OTel
  `trace_id`/`span_id` + `AsyncLocalStorage` correlation (avoiding Bun auto-hook and
  worker-transport breaks), programmatic OTel SDK init on Bun vs. Node `--import` loader,
  and Node vs. Bun `console` FD quirks.
- [Security, Config, And Docker](reference/security-config-and-docker.md) — Fail-fast Zod
  v4 env config and env-loader precedence traps, OWASP defenses (prototype pollution,
  ReDoS, SSRF, `Bun.spawn`/`execFile`, path containment, `timingSafeEqual`, helmet,
  `--permission`), and multi-stage `oven/bun:1-slim`/`1-distroless`/`--compile` and
  `node:22-slim`/`24-slim` + `dumb-init` Dockerfiles.
