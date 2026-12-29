# Databases And Migrations

Default greenfield Enterprise Go persistence to **`github.com/jackc/pgx/v5`**
(native PostgreSQL pool), **`sqlc`** (compile-time typed SQL queries), and
**`github.com/pressly/goose`** (embedded SQL and Go migrations), with verified parity
for brownfield `database/sql`, GORM `v1.30+`, `ent` `v0.14.x`, and Atlas `v1.x`.

For `sqlc.yaml`, `sqlc vet`, `ent` code generation, and CI drift checks, load
`go-tooling-guide` and consult
`go-tooling-guide -> reference/codegen-sqlc-buf-and-kubebuilder.md`. For
`testcontainers-go` PostgreSQL and `goose` migration test suites, load
`go-testing-guide` and consult
`go-testing-guide -> reference/enterprise-http-rpc-db-and-cli-testing.md`.

## Greenfield Stack: `pgx/v5`, `sqlc`, And `goose`

### Connection Pool Architecture (`pgxpool`)

Initialize one `*pgxpool.Pool` per database at the composition root and inject it into
repositories. Use `pgxpool.New2` for modern `pgx/v5` connection-resolution semantics,
or `pgxpool.ParseConfig` + `pgxpool.NewWithConfig` when configuring pool sizing,
connection lifetimes, or `AfterConnect` type registrations:

```go
func OpenPool(ctx context.Context, dsn string) (*pgxpool.Pool, error) {
	cfg, err := pgxpool.ParseConfig(dsn)
	if err != nil {
		return nil, fmt.Errorf("parse postgres dsn: %w", err)
	}
	cfg.MaxConns = 25
	cfg.MinConns = 4
	cfg.MaxConnLifetime = 30 * time.Minute
	cfg.MaxConnIdleTime = 5 * time.Minute
	cfg.HealthCheckPeriod = 30 * time.Second

	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		return nil, fmt.Errorf("create pgx pool: %w", err)
	}
	pingCtx, cancel := context.WithTimeout(ctx, 5*time.Second)
	defer cancel()
	if err := pool.Ping(pingCtx); err != nil {
		pool.Close()
		return nil, fmt.Errorf("ping postgres: %w", err)
	}
	return pool, nil
}
```

- **Size pools against total replica count:** Budget `MaxConns * replicas` strictly below
  PostgreSQL's `max_connections` (or PgBouncer transaction-pool capacity). When routing
  through PgBouncer in transaction pooling mode, configure
  `cfg.ConnConfig.DefaultQueryExecMode = pgx.QueryExecModeSimpleProtocol` (or
  `QueryExecModeCacheDescribe` if PgBouncer prepared-statement support is enabled).
- **Use native PostgreSQL capabilities directly:** Leverage `pgx.Batch` and
  `pool.CopyFrom` for bulk writes, `LISTEN`/`NOTIFY` on dedicated connections, native
  `netip.Addr`/`netip.Prefix`, and `pgx.CollectRows` + `pgx.RowToStructByName` for
  dynamic filter queries that do not fit static `sqlc` templates.

### Transaction Boundaries With `sqlc`

Keep transaction ownership in the service or repository unit-of-work boundary, never
inside HTTP handlers. Pass `pgx.Tx` into `sqlc`-generated queries via `q.WithTx(tx)`
and guarantee rollback on every error or panic path:

```go
func (r *OrderRepository) CreateWithOutbox(ctx context.Context, ord Order, evt OutboxEvent) error {
	tx, err := r.pool.BeginTx(ctx, pgx.TxOptions{})
	if err != nil {
		return fmt.Errorf("begin tx: %w", err)
	}
	defer func() { _ = tx.Rollback(ctx) }()

	qtx := r.queries.WithTx(tx)
	if err := qtx.InsertOrder(ctx, toInsertOrderParams(ord)); err != nil {
		return fmt.Errorf("insert order: %w", err)
	}
	if err := qtx.InsertOutboxEvent(ctx, toOutboxParams(evt)); err != nil {
		return fmt.Errorf("insert outbox event: %w", err)
	}
	if err := tx.Commit(ctx); err != nil {
		return fmt.Errorf("commit tx: %w", err)
	}
	return nil
}
```

- **Translate driver errors at the repository boundary:** Map `pgx.ErrNoRows` to a
  domain sentinel (`ErrNotFound`) and inspect `*pgconn.PgError` SQLSTATE codes
  (`23505` unique violation -> `ErrConflict`, `40001` serialization failure ->
  retryable) inside the repository so domain services never import `pgx` or `pgconn`.

### Schema Migrations With `goose`

- **Embed SQL migrations once:** Store ordered SQL files under
  `internal/storage/migrations/` with `//go:embed migrations/*.sql`, and point `sqlc`'s
  `schema` directly at the same directory so schema migrations and typed queries never
  drift.
- **Run migrations out of band from web replicas:** Execute `goose.UpContext` via a
  dedicated migration subcommand (`myservice migrate up`) or Kubernetes pre-deploy job
  rather than racing N starting web pods against DDL locks.
- **Expand-and-contract DDL:** Ship additive columns/tables first, deploy code that
  handles both old and new shapes, backfill asynchronously, and drop obsolete columns in
  a subsequent release so rollbacks stay safe.

## Brownfield Persistence And Migration Parity

Preserve existing persistence and migration stacks in brownfield repositories:

- **`database/sql`:** Configure `SetMaxOpenConns`, `SetMaxIdleConns`,
  `SetConnMaxLifetime`, and `SetConnMaxIdleTime` explicitly; always `defer rows.Close()`
  and check `rows.Err()` after iteration. Use `github.com/jackc/pgx/v5/stdlib` when a
  library requires `*sql.DB` against PostgreSQL.
- **`GORM` (`gorm.io/gorm`, `v1.30+`):** For existing GORM repositories on `v1.30+`,
  prefer the type-safe generics API over reusing mutable `*gorm.DB` query chains (which
  cause accidental `WHERE`-clause pollution across scopes). Note that `FirstOrCreate`
  and `Save` are intentionally omitted from the generic interface—use explicit upsert
  clauses or traditional GORM methods when those operations are required:

```go
// GORM v1.30+: type-safe generic queries without mutable *gorm.DB chain leakage.
user, err := gorm.G[User](db).Where("email = ?", email).First(ctx)
if err != nil {
	return User{}, fmt.Errorf("find user: %w", err)
}
```

- **`ent` (`entgo.io/ent`, `v0.14.x`):** Preserve existing graph schemas under
  `ent/schema/` and typed clients generated via `entgo.io/ent/cmd/ent`; eager-load
  required edges explicitly to avoid N+1 query loops.
- **`Atlas` (`v1.x` CLI And `ariga.io/atlas/atlasexec`):** For declarative schema
  management, pair the `Atlas` `v1.x` CLI (`atlas migrate diff`, `atlas migrate apply`,
  `atlas migrate drift`, `atlas security scan`) with **`ariga.io/atlas/atlasexec`**
  (`atlasexec.NewWorkingDir`, `atlasexec.NewClient`) for programmatic Go execution.
  Never import the standalone `ariga/atlas-go-sdk` repository—it was archived in July
  2025.
