# Project Layout And Composition

Structure enterprise TypeScript repositories around shared domain capabilities, thin
replaceable delivery adapters, and a single explicit composition root.

## Greenfield Default Layout (Applications, Services, And CLIs)

Default new applications, services, and CLIs to `src/lib/<capability>/` + `src/lib/shared/`
+ thin adapter directories (`src/cli/`, `src/api/`, `src/workers/`):

```text
my-service/
  package.json                 # "type": "module", scripts, dependencies
  bun.lock                     # committed text lockfile (or pnpm-lock.yaml on Node)
  bunfig.toml                  # install security + test coverage defaults
  tsconfig.json                # strict TS covering src/ and tests/
  biome.json                   # Biome v2 formatter + linter (src/ and tests/)
  src/
    bootstrap.ts               # single Composition Root wiring config, pools, repos, services
    lib/
      shared/                  # strictly domain-neutral primitives (clock, errors, ids, logger port)
        index.ts               # explicit named re-exports only
        clock.ts
        logger.ts
        paths.ts
      billing/                 # business capability package (focused 50-250L modules)
        index.ts               # explicit public facade (named re-exports only)
        types.ts               # immutable domain models, as const unions, branded IDs
        schemas.ts             # Zod v4 boundary schemas
        errors.ts              # typed Error subclasses
        ports.ts               # repository & external gateway interfaces
        service.ts             # pure use cases depending only on ports
        drizzle-repo.ts        # persistence adapter implementing ports
    api/                       # thin HTTP adapter (Hono / Fastify routes & middleware)
      app.ts
      routes/
        billing.ts
      server.ts                # Bun.serve / Node HTTP entrypoint + SIGTERM drain
    cli/                       # thin CLI adapters (<= 80-120L per command file)
      reconcile.ts
    workers/                   # thin queue consumers (BullMQ worker entrypoints)
      billing-worker.ts
  drizzle/                     # committed versioned SQL migrations + journal
  tests/
    unit/
    integration/
    contract/
```

## Publishable npm Library Layout

For reusable npm packages consumed externally, expose a clean root entry `src/index.ts`
(and optional subpath entries `src/testing.ts`) backed by the exact same internal
`src/lib/<capability>/` structure, and declare explicit `exports` + `files: ["dist"]` in
`package.json` so consumers cannot reach into internal submodules.

## Dependency Direction And Ports/Adapters

Enforce strict inward dependency direction:

- **Adapters (`src/api/`, `src/cli/`, `src/workers/`)** import from
  `src/lib/<capability>/index.ts` and `src/bootstrap.ts`.
- **Capabilities (`src/lib/<capability>/`)** depend only on their own submodules,
  `src/lib/shared/index.ts`, and narrow port interfaces — **never** on Hono/Fastify
  `Context`, CLI parsers, `process.env`, or `process.exit()`.
- **Domain-neutral `src/lib/shared/`** stays tiny and strictly generic (clock, logger
  interface, path safety, generic Result/Error base). Never dump business models or
  framework code into `shared/`.

## Single Composition Root (`src/bootstrap.ts`)

Avoid module-scope singletons (`export const db = drizzle(...)`) that trigger I/O on
import. Build and wire the object graph once in an explicit factory that accepts parsed
config and returns a `close()` teardown hook:

```ts
export interface AppContainer {
  readonly billingService: BillingService;
  readonly logger: Logger;
  close(): Promise<void>;
}

export function createAppContainer(config: AppConfig): AppContainer {
  const logger = createLogger(config.logLevel);
  const { sql, db } = createDatabase(config.databaseUrl);
  const invoiceRepo = createDrizzleInvoiceRepo(db);
  const billingService = createBillingService({ invoiceRepo, clock: systemClock, logger });

  return {
    billingService,
    logger,
    async close() {
      await sql.end({ timeout: 5 });
    },
  };
}
```

## Workspace Monorepo Boundaries

When a repo houses multiple deployables (`apps/api`, `apps/worker`) sharing domain code
(`packages/domain`, `packages/db`), use Bun native `workspaces` + `catalog:` (or
`pnpm-workspace.yaml` + `catalog:`), reference internal packages via `"workspace:*"`,
declare explicit `exports` on every internal package, and enforce acyclic dependencies
(`apps/*` → `packages/*`, never `packages/*` → `apps/*`).
