# Databases And Migrations

Production SQLAlchemy 2.0 and Alembic architecture for reliable connection pooling,
async-safe ORM usage, clean transaction boundaries, and zero-downtime PostgreSQL schema
migrations.

## SQLAlchemy 2.0 Async Foundation

Configure SQLAlchemy 2.0 explicitly so async code never trips `MissingGreenlet` errors or
exhausts database connections:

```python
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import AsyncAttrs, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(AsyncAttrs, DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
```

- **Explicit constraint `naming_convention`:** Always set deterministic constraint names on
  `MetaData` from day one — otherwise Alembic autogenerate cannot reliably identify or drop
  unnamed constraints across environments.
- **`expire_on_commit=False` on `async_sessionmaker`:** By default, `commit()` expires all
  loaded ORM attributes; accessing an expired attribute later in async code triggers an
  implicit synchronous lazy load and crashes with `MissingGreenlet`. Always set
  `expire_on_commit=False`.
- **Forbid implicit lazy loading in async (`lazy="raise"` or explicit `selectinload`):**
  Configure relationships with `lazy="raise"` (forcing callers to explicitly pass
  `.options(selectinload(...))` or `.options(joinedload(...))` per query — eliminating
  silent N+1 queries and `MissingGreenlet`), or `lazy="selectin"` when a relationship is
  always small and needed. Inherit from `AsyncAttrs` if explicit `await
  obj.awaitable_attrs.rel` is occasionally required.
- **Tune connection pools to worker count:** Always set `pool_pre_ping=True` (detects
  connections dropped by proxies/firewalls) and `pool_recycle` (shorter than DB idle
  timeout). Calculate total max connections across replicas:
  `replicas * workers_per_replica * (pool_size + max_overflow) < postgres_max_connections`
  (or front Postgres with PgBouncer).
- **Use typed SQLAlchemy 2.0 syntax exclusively:** Declare columns with `Mapped[T]` and
  `mapped_column(...)`, and build queries with `select(...)`, `insert(...)`, `update(...)`
  — never legacy 1.x `session.query(...)`.

## Repository And Unit Of Work Transaction Boundaries

- **Keep transaction boundaries in the Service Layer / Unit of Work, never inside
  individual repository methods:** Repositories call `session.add(...)` and `await
  session.flush()` (when generated IDs are needed), while the Unit of Work context manager
  owns `await session.commit()` and `await session.rollback()` so multi-repository use
  cases succeed or fail atomically.
- **Map ORM rows to pure domain dataclasses** at the repository boundary so SQLAlchemy
  session state never leaks into `src/lib/` domain logic or API serialization.

## Zero-Downtime Alembic Migrations (PostgreSQL)

Never run `alembic upgrade head` inside web-worker container startup scripts — multiple
replicas racing on DDL corrupt or crash rolling deployments. Run migrations as an
**isolated pre-deploy job or Kubernetes init-container** before rolling new app replicas.

### Preventing Lock-Queue Outages (`lock_timeout` + `CONCURRENTLY`)

In PostgreSQL, a blocked DDL command (`ALTER TABLE`, `CREATE INDEX`) queues behind an
active long-running query and **blocks every subsequent read/write query** behind itself,
causing an immediate outage. Guard every production migration:

1. **Set a strict `lock_timeout`:** Fail fast if the lock cannot be acquired within a few
   seconds (and let the deployment job retry with backoff):

```python
from alembic import op
import sqlalchemy as sa


def upgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '2s';")
    op.execute("SET LOCAL statement_timeout = '30s';")
    op.add_column("orders", sa.Column("external_ref", sa.String(128), nullable=True))
```

2. **Create and drop indexes `CONCURRENTLY` inside `autocommit_block()`:** PostgreSQL
   forbids `CREATE INDEX CONCURRENTLY` inside a transaction block, and Alembic wraps
   migrations in a transaction by default:

```python
def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_orders_external_ref "
            "ON orders (external_ref);"
        )


def downgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("DROP INDEX CONCURRENTLY IF EXISTS ix_orders_external_ref;")
```

3. **Use Expand-Migrate-Contract for destructive or constraint-tightening changes:**
   - **Expand:** Add the new column nullable (or add a `CHECK (... IS NOT NULL) NOT VALID`
     constraint in Postgres, then `ALTER TABLE ... VALIDATE CONSTRAINT` without holding an
     `ACCESS EXCLUSIVE` table scan lock). Deploy code that dual-writes old and new shapes.
   - **Migrate (Backfill):** Backfill historical rows in small batched transactions outside
     the migration lock window.
   - **Contract:** Deploy code that reads/writes only the new column; drop the legacy
     column in a subsequent release.
4. **Never use `batch_alter_table` blindly on large PostgreSQL tables:** Emulated table
   rebuilds copy the entire table under exclusive locks. Reserve `batch_alter_table` for
   SQLite local/embedded schemas.
5. **Configure async `alembic/env.py` with `compare_type=True`** so autogenerate detects
   column type and length drift, and always review generated migrations before committing.
