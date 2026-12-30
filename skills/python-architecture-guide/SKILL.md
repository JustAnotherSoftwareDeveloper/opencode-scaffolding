---
name: python-architecture-guide
description: "Use as passive guidance for enterprise Python 3.11+ system architecture: src/lib/<capability>/ layout, Cosmic Python DI, Click/Typer CLIs, FastAPI/ASGI services, SQLAlchemy 2.0/Alembic, background workers, runtime/concurrency, OpenTelemetry/structlog, OWASP security, and uv Dockerfiles."
selection:
  role: reference
  tags:
    actions: [architect Python system, design Python service, design Python CLI, containerize Python app]
    inputs: [Python architecture requirements, service or CLI design, container requirements]
    outputs: [enterprise Python architecture guidance]
    topics: [Python architecture, FastAPI, Click, Typer, SQLAlchemy, Alembic, Docker, OpenTelemetry, security]
    environments: [Python application, Python service, Python CLI, Python library, Docker, scripts/python]
    constraints: [passive reference, preserve existing brownfield architecture unless migrating]
  use_when:
    - "designing Python project structure, CLIs, web services, DB migrations, workers, observability, security, or Dockerfiles"
  not_for:
    - "code-level syntax, enums, typing idioms, or unit-test craft (use python-style-guide)"
    - "uv, Ruff, Pyright, Mypy, or wheel build/publishing commands (use python-tooling-guide)"
    - "high-level test pyramid, Testcontainers, xdist, or coverage strategy (use python-testing-guide)"
  supports: [enterprise-python-writer, skill-script-python-writer]
class: documentation
---

# Enterprise Python Architecture Guide

Passive architectural reference for designing production-grade Python 3.11+ applications,
CLIs, web services, background workers, libraries, and containers.

In brownfield repositories, preserve the existing directory layout, framework, and runtime
conventions unless refactoring is explicitly authorized. Apply these architectures as
defaults for new projects and new capabilities.

## Reference Files

- [Project Layout And Composition](reference/project-layout-and-composition.md) — Default
  `src/lib/<capability>/` + `src/lib/shared/` (or named Layer 0 packages) + thin adapter
  layout, publishable library `src/<pkg>/` namespacing, Cosmic Python (Domain, Service,
  Repository, Unit of Work), explicit Composition Root (`bootstrap.py`), and `uv`
  workspace boundaries.
- [CLI Architecture](reference/cli-architecture.md) — Enterprise Click/Typer CLIs aligned
  with `clig.dev`: thin `src/cli/` adapters, `stdout` vs. `stderr` purity, `--output json`,
  `ExitCode(IntEnum)`, 4-tier config precedence, independent `isatty()` / `NO_COLOR`,
  non-interactive flags, and `SIGINT`/`SIGTERM` cleanup.
- [Web Services And APIs](reference/web-services-and-apis.md) — Production FastAPI/ASGI
  services: `lifespan` storing pools/clients on `app.state`, `Annotated` + `Depends`,
  Pydantic v2 edge DTOs, pure ASGI middleware (avoiding `BaseHTTPMiddleware` pitfalls),
  sync vs. async route hygiene, RFC 9457 errors, `/healthz` & `/readyz`, and pagination.
- [Databases And Migrations](reference/databases-and-migrations.md) — SQLAlchemy 2.0
  async/sync pools (`pool_pre_ping`, `expire_on_commit=False`, `lazy="selectin"` /
  `AsyncAttrs`), deterministic constraint naming conventions, Repository/UoW transactions,
  and zero-downtime PostgreSQL Alembic migrations (`lock_timeout`, `autocommit_block` +
  `CREATE INDEX CONCURRENTLY`, Expand-Migrate-Contract).
- [Background Workers And Resilience](reference/background-workers-and-resilience.md) —
  Dramatiq/Celery/async workers: Transactional Outbox, idempotency keys and DB unique
  constraints, Tenacity exponential backoff + jitter, granular `httpx.Timeout` on shared
  pooled clients, Dead Letter Queues, bounded caches, and graceful `SIGTERM` drain.
- [Concurrency And Runtime Mechanics](reference/concurrency-and-runtime-mechanics.md) —
  CPython event-loop blocking detection, `TaskGroup`/`timeout`, `CancelledError` /
  `uncancel()`, `Semaphore` backpressure, `contextvars` across `to_thread` vs.
  `run_in_executor`, free-threaded Python (`3.13t`/`3.14t`), `sys.path`/`-P`, PEP 420
  namespaces, `.so` > `.py` loader precedence, and `importlib.resources`/`metadata`.
- [Observability And Logging](reference/observability-and-logging.md) — Production
  `structlog` + stdlib `ProcessorFormatter`, non-blocking bounded `QueueHandler` /
  `QueueListener` for async apps, OpenTelemetry `trace_id`/`span_id` log correlation and
  W3C propagation, `structlog.contextvars`, PII redaction, and stdlib `logging` gotchas.
- [Security, Config, And Docker](reference/security-config-and-docker.md) — Fail-fast
  `pydantic-settings` with `secrets_dir="/run/secrets"`, OWASP Python defenses (SSRF DNS/IP
  validation, `cryptography` AEAD + Argon2id, `subprocess`, path containment, `tarfile`
  `filter="data"`), and production multi-stage `uv` Dockerfiles with non-root users and
  build-time import smoke tests.
