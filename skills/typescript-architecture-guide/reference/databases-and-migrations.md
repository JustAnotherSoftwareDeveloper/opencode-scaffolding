# Databases And Migrations

Use typed SQL/ORM boundaries with explicit connection pooling, short transactional scopes,
versioned SQL migrations, and zero-downtime PostgreSQL rollouts.

## PostgreSQL Connection Pooling (Bun And Node.js)

Never open a fresh TCP connection per request, and never instantiate a pool at module
import time — build the pool inside `src/bootstrap.ts` and close it during graceful
shutdown *after* HTTP/worker draining finishes.

- **Bun-first with Drizzle + `postgres` (`postgres-js`):**

```ts
import { drizzle } from "drizzle-orm/postgres-js";
import postgres from "postgres";
import * as schema from "./schema.ts";

export function createDatabase(databaseUrl: string) {
  const sql = postgres(databaseUrl, {
    max: 20,
    idle_timeout: 30,
    connect_timeout: 5,
    max_lifetime: 60 * 30,
    // Set prepare: false ONLY when behind PgBouncer in transaction pooling mode
    prepare: true,
  });
  return { sql, db: drizzle(sql, { schema }) };
}
```

- **Node.js LTS with Drizzle + `pg.Pool` (`node-postgres`):** Configure `max`,
  `idleTimeoutMillis`, `connectionTimeoutMillis`, and always attach a `pool.on("error", ...)`
  listener so idle client disconnects do not crash the process with an unhandled `'error'`
  event.
- **PgBouncer transaction pooling:** When routing through PgBouncer in transaction mode
  (or RDS Proxy / Supabase Pooler), disable server-side prepared statements (`prepare:
  false` in `postgres-js`) and avoid session-level state (`SET` without `LOCAL`, advisory
  locks across statements, temporary tables).

## Drizzle ORM Transactions And Repository Boundaries

- **Keep transactions strictly DB-bound:** `db.transaction(async (tx) => { ... })` checks
  out one dedicated connection, executes `BEGIN`, commits on return, and rolls back on
  throw. Never make outbound HTTP calls, send emails, or run slow CPU tasks inside a
  transaction block — holding locks open saturates the pool.
- **Hide ORM types behind capability repositories:** Keep Drizzle `schema.ts` and query
  builders inside `src/lib/<capability>/drizzle-repo.ts` (or a dedicated `packages/db`),
  returning plain domain models defined in `types.ts` so services and unit tests remain
  decoupled from Drizzle internals.
- **Prisma note (brownfield):** When maintaining Prisma repos, share one `PrismaClient`
  per container, prefer `prisma migrate deploy` in pre-deploy jobs (never `db push` in
  production), and bound interactive `$transaction` timeouts explicitly.

## Production Migrations: `drizzle-kit generate` + Programmatic `migrate()`

- **Never run `drizzle-kit push` in production:** `push` bypasses migration history and
  can issue destructive `DROP COLUMN` or blocking table-rewrite DDL silently.
- **Generate and commit explicit SQL migrations:** Run `drizzle-kit generate` during
  development, inspect every generated `.sql` file under `drizzle/`, and commit both the
  SQL files and `drizzle/meta/_journal.json` to Git.
- **Run migrations as an isolated pre-deploy job (never inside web server boot):** Running
  DDL inside multi-replica web startup causes lock races and failed health checks. Execute
  a dedicated entrypoint with `max: 1`:

```ts
// src/db/migrate.ts
import { drizzle } from "drizzle-orm/postgres-js";
import { migrate } from "drizzle-orm/postgres-js/migrator";
import postgres from "postgres";

const databaseUrl = process.env.DATABASE_URL;
if (!databaseUrl) throw new Error("DATABASE_URL is required");
const sql = postgres(databaseUrl, { max: 1 });
try {
  await migrate(drizzle(sql), { migrationsFolder: "./drizzle" });
} finally {
  await sql.end();
}
```

## Zero-Downtime PostgreSQL Migration Rules

Rolling deployments run old and new application code simultaneously against the same
schema. Protect availability with three rules:

1. **Always set a short `lock_timeout` on DDL:** An `ALTER TABLE` waiting for an
   `ACCESS EXCLUSIVE` lock queues every subsequent `SELECT`/`INSERT` behind it and takes
   down production. Prefix migrations with `SET LOCAL lock_timeout = '3s';` so a blocked
   migration fails fast and retries safely rather than wedging traffic.
2. **Create indexes concurrently outside transactions:** Standard `CREATE INDEX` locks out
   writes. Use `CREATE INDEX CONCURRENTLY IF NOT EXISTS ...` in a non-transactional
   migration step (verify `pg_index.indisvalid` if a prior attempt aborted).
3. **Use Expand-Migrate-Contract for breaking changes:**
   - **Expand:** Add nullable new column / dual-write in application code.
   - **Migrate:** Backfill in bounded batches (e.g., 1,000 rows per transaction), then add
     `NOT NULL` safely via a `CHECK (col IS NOT NULL) NOT VALID` followed by
     `VALIDATE CONSTRAINT` (which takes only `SHARE UPDATE EXCLUSIVE`, not `ACCESS EXCLUSIVE`).
   - **Contract:** Deploy code that no longer reads the old column, then drop it in a later
     release.
