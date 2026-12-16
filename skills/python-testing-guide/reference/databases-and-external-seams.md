# Databases And External Seams

Integration tests should exercise real SQL engines, real migrations, real ASGI routing,
and realistic HTTP boundaries while staying 100% hermetic, fast, and order-independent.

## Testcontainers + SQLAlchemy 2.0 `create_savepoint` Rollback Pattern

Never substitute SQLite in-memory databases to test PostgreSQL-specific queries, JSONB,
`FOR UPDATE SKIP LOCKED`, partial unique indexes, or Alembic migrations — dialect drift
hides real production bugs.

Instead, spin up a real **PostgreSQL Testcontainer** once per session (or per `pytest-xdist`
worker), run Alembic migrations once, and isolate every test function in microseconds
using SQLAlchemy 2.0's **`join_transaction_mode="create_savepoint"`**:

```python
from collections.abc import AsyncIterator, Iterator
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from testcontainers.postgres import PostgresContainer


@pytest.fixture(scope="session")
def postgres_url(worker_id: str) -> Iterator[str]:
    """One isolated PostgreSQL container per xdist worker ('master' when serial)."""
    with PostgresContainer("postgres:16-alpine") as pg:
        url = pg.get_connection_url(driver="asyncpg")
        yield url


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def db_engine(postgres_url: str) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(postgres_url, pool_pre_ping=True)
    # Apply real Alembic migrations (or Base.metadata.create_all) once per worker session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture(scope="function", loop_scope="session")
async def db_session(db_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Outer transaction rolls back post-test; app code may call session.commit() freely."""
    async with db_engine.connect() as connection:
        outer_tx = await connection.begin()
        async with AsyncSession(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        ) as session:
            try:
                yield session
            finally:
                await outer_tx.rollback()
```

- **Why `join_transaction_mode="create_savepoint"` beats `TRUNCATE`:** Application code and
  Units of Work can call `await session.commit()` and `await session.rollback()` normally;
  SQLAlchemy transparently converts them into `SAVEPOINT` commits/rollbacks, and
  `await outer_tx.rollback()` wipes all test mutations in microseconds with zero table
  locks.
- **Test Alembic migrations explicitly:** Include an integration test running
  `alembic upgrade head` → `alembic downgrade base` (or `-1`) → `alembic upgrade head` on
  a fresh database, plus a schema-drift check comparing `Base.metadata` against the
  migrated DB (`alembic.autogenerate.compare_metadata`).

## HTTP And ASGI Boundary Testing

- **FastAPI / ASGI tests:** Always use `TestClient(app)` as a context manager (`with
  TestClient(app) as client:`) so `lifespan` startup/shutdown runs. For async tests with
  `httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test")`, note that
  `ASGITransport` does **not** automatically invoke ASGI `lifespan` events unless you wrap
  the app with `asgi-lifespan` (`LifespanManager(app)`) or override `app.state` fixtures
  explicitly. Inject test sessions via `app.dependency_overrides[get_session] = ...` and
  clear `app.dependency_overrides.clear()` in teardown.
- **Outbound `httpx` mocking with `respx`:** Intercept `httpx` requests cleanly at the
  transport layer (asserting exact URL, method, headers, and JSON body while returning
  realistic status codes, timeouts, and error payloads) without monkeypatching `httpx`
  internals:

```python
import httpx
import respx


@respx.mock
async def test_gateway_retries_on_503() -> None:
    route = respx.post("https://pay.example/v1/charges").mock(
        side_effect=[
            httpx.Response(503, json={"error": "overloaded"}),
            httpx.Response(200, json={"charge_id": "ch_123"}),
        ]
    )
    async with httpx.AsyncClient(base_url="https://pay.example") as client:
        result = await post_charge(client, {"amount": 500}, idempotency_key="k1")

    assert result["charge_id"] == "ch_123"
    assert route.call_count == 2
```

- **Real local sockets (`pytest-httpserver`):** When testing TLS, redirects, streaming,
  timeouts, or non-`httpx` HTTP clients (`urllib`, `aiohttp`, `requests`), spin up a
  hermetic local HTTP server with `pytest-httpserver` rather than patching socket layers.

## Time, Randomness, And Filesystem Isolation

- **Deterministic clocks (`time-machine`):** Freeze or travel system clocks cleanly
  (C-level interception that works across `datetime.now(UTC)`, `time.time()`, and
  third-party libraries) or inject a `Clock` protocol into domain services. Never write
  `time.sleep(2)` in unit tests to verify TTLs or expirations.
- **Filesystem & environment isolation:** Use pytest's built-in `tmp_path` (function scope)
  and `tmp_path_factory` (session scope) for every file test, and `monkeypatch.setenv` /
  `monkeypatch.chdir` so environment and working-directory state always revert cleanly.
- **Diagnosing pass-alone / fail-together leaks:** Check the four usual culprits in order:
  (1) mutated module globals or caches (`lru_cache.cache_clear()`), (2) leaked `os.environ`
  or `cwd`, (3) modified `sys.modules` or `app.dependency_overrides`, and (4) shared
  external DB rows or files outside `tmp_path`.
