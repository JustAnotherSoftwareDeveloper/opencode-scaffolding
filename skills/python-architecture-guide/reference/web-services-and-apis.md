# Web Services And APIs

Production architecture for FastAPI and ASGI services: clean lifecycle ownership, strict
edge DTO separation, non-blocking event-loop discipline, pure ASGI middleware, and
RFC 9457 error contracts.

## Lifespan Ownership And `app.state` (No Module Globals)

Never initialize DB engines, Redis pools, or `httpx.AsyncClient` at module import time or
mutate module-level `global engine = None` variables. Use FastAPI's `lifespan` async
context manager (replacing deprecated `@app.on_event`), store resources on **`app.state`**,
and inject them via `Annotated[..., Depends(...)]`:

```python
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = app.state.settings
    engine = create_async_engine(
        settings.database_url.get_secret_value(),
        pool_size=20,
        max_overflow=10,
        pool_pre_ping=True,
        pool_recycle=1800,
    )
    app.state.engine = engine
    app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
    app.state.http_client = httpx.AsyncClient(
        timeout=httpx.Timeout(connect=5.0, read=15.0, write=5.0, pool=5.0),
        limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
    )
    try:
        yield
    finally:
        await app.state.http_client.aclose()
        await engine.dispose()


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    session_factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async with session_factory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
```

Use an application factory (`def create_app(settings: Settings | None = None) -> FastAPI:`)
so tests construct isolated app instances with overridden settings and dependencies.

## Thin Routers And Strict Edge DTOs

- **Organize endpoints by capability with `APIRouter`** under `src/api/routers/` and mount
  versioned prefixes (`/v1/orders`). Keep handlers thin: parse Pydantic request DTOs, call
  a `src/lib/<capability>` service function, and return explicit Pydantic response DTOs.
- **Never expose SQLAlchemy ORM models directly as responses:** Define explicit `*Create`,
  `*Update`, and `*Response` Pydantic v2 models (`model_config = ConfigDict(from_attributes=True)`)
  so internal DB columns never leak and response serialization never triggers async lazy
  loads.
- **Sync `def` vs. `async def` route hygiene:**
  - Declare routes `async def` **only** when all I/O inside them is genuinely non-blocking
    (`asyncpg`, `httpx.AsyncClient`, async Redis).
  - Declare routes plain `def` if they invoke synchronous SDKs, blocking file I/O, or
    synchronous SQLAlchemy — Starlette automatically dispatches sync routes to its worker
    threadpool so they do not stall the event loop.

## Pure ASGI Middleware Over `BaseHTTPMiddleware`

Avoid Starlette's `BaseHTTPMiddleware` (`@app.middleware("http")`) in production services:

- `BaseHTTPMiddleware` runs the inner app inside a separate task/context frame, causing
  **`contextvars` mutations set during or after `call_next` to vanish** before reaching
  outer middleware or Uvicorn request logs.
- It wraps and buffers streams in ways that can deadlock or break `StreamingResponse` and
  large request body consumption.

Write **pure ASGI middleware** instead, and **always guard non-HTTP scopes** so you never
intercept or break `"lifespan"` or `"websocket"` handshakes:

```python
from starlette.types import ASGIApp, Message, Receive, Scope, Send
import structlog


class RequestIdMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", ()))
        request_id = headers.get(b"x-request-id", b"").decode("latin-1") or new_request_id()
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)

        async def send_with_header(message: Message) -> None:
            if message["type"] == "http.response.start":
                raw_headers = list(message.get("headers", ()))
                raw_headers.append((b"x-request-id", request_id.encode("latin-1")))
                message["headers"] = raw_headers
            await send(message)

        try:
            await self.app(scope, receive, send_with_header)
        finally:
            structlog.contextvars.clear_contextvars()
```

## Error Contracts, Probes, Pagination, And `BackgroundTasks`

- **Centralized RFC 9457 Problem Details handlers:** Register FastAPI exception handlers
  that translate `src/lib/` domain exceptions (`NotFoundError` → 404, `ConflictError` →
  409, `InsufficientFundsError` → 422, unhandled → 500 without leaking internals) into
  consistent `application/problem+json` payloads (`type`, `title`, `status`, `detail`,
  `instance`).
- **Separate `/healthz` (liveness) from `/readyz` (readiness):** `/healthz` returns `200`
  immediately if the event loop is alive (zero external dependencies, preventing cascading
  container restarts during DB blips). `/readyz` checks critical dependencies (e.g., fast
  `SELECT 1` with a short timeout) so load balancers stop routing traffic until ready.
- **Use cursor/keyset pagination** (`limit` + opaque `cursor`) instead of `OFFSET`/`LIMIT`
  for large or mutating collections, and require an `Idempotency-Key` header on state-
  mutating POST endpoints where retries could duplicate side effects.
- **Know `BackgroundTasks` limits:** FastAPI's `BackgroundTasks` runs in-process after
  sending the response and is lost if the container crashes or scales down. Use it only for
  best-effort ephemeral tasks; use a durable queue + Transactional Outbox for anything
  that must not be dropped.
