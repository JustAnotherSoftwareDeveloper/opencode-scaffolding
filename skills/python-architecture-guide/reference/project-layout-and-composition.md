# Project Layout And Composition

Structure Python codebases so domain logic stays pure, framework-free, and fast to unit
test while entrypoints remain thin and interchangeable.

## Default Greenfield Layout: `src/lib/<capability>/` + Thin Adapters

Default new applications, services, and CLIs to a `src/` layout (preventing accidental
imports of uninstalled checkout files) organized around **shared-by-default capability
packages** under `src/lib/` and thin transport/CLI adapters alongside them:

```text
my-service/
├── .python-version
├── pyproject.toml
├── uv.lock
├── Dockerfile
├── .dockerignore
├── src/
│   ├── lib/                       # Pure, framework-agnostic domain & capability layer
│   │   ├── __init__.py
│   │   ├── shared/                # Minimal domain-neutral primitives (greenfield user apps)
│   │   │   ├── __init__.py        # Explicit __all__ facade
│   │   │   ├── clock.py
│   │   │   ├── files.py
│   │   │   └── telemetry.py
│   │   └── billing/               # Cohesive domain capability package
│   │       ├── __init__.py        # Explicit __all__ public facade
│   │       ├── models.py          # Immutable dataclasses, value objects, enums
│   │       ├── errors.py          # Capability exception hierarchy
│   │       ├── protocols.py       # Repository, UnitOfWork, Gateway Protocols
│   │       ├── service.py         # Pure orchestration / use cases
│   │       └── repository.py      # Concrete SQLAlchemy / HTTP adapter(s)
│   ├── api/                       # Thin FastAPI/ASGI adapter layer (routers, DTOs, lifespan)
│   │   ├── __init__.py
│   │   ├── app.py
│   │   └── routers/
│   ├── cli/                       # Thin Click/Typer command adapters (<= ~80-120 lines/file)
│   │   ├── __init__.py
│   │   └── billing_cli.py
│   ├── workers/                   # Thin Dramatiq/Celery/async worker entrypoints
│   └── bootstrap.py               # Single explicit Composition Root
└── tests/
    ├── conftest.py
    ├── unit/
    ├── integration/
    └── contract/
```

Configure `hatchling` (`packages = ["src/lib", "src/api", "src/cli"]`) or native `uv_build`
(`module-root = "src"`, `module-name = ["lib", "api", "cli"]`) so every top-level package
under `src/` installs cleanly.

### Domain-Neutral Primitives: `src/lib/shared/` vs. Named Layer 0 Packages

Place domain-neutral primitives in a minimal `src/lib/shared/` package for greenfield
user applications, or in named Layer 0 foundational packages (`lib.errors`, `lib.fs`,
`lib.markdown`, `lib.json_schema`) when strict acyclic separation is enforced.
Centralized `scripts/python/` enforces the named Layer 0 rule with zero `shared/`
grab-bag.

### Exception For Publishable Libraries (PyPI / Internal Indexes)

Never publish a reusable library to PyPI or a shared index with a generic top-level `lib`
package — two installed libraries shipping `lib/` will collide in `site-packages`. For
distributable libraries whose consumers write `import acme_billing`, place the identical
capability-package architecture inside a unique top-level package namespace:

```text
src/acme_billing/
├── __init__.py        # Public library API + __all__
├── py.typed           # PEP 561 typed-package marker
├── shared/
├── invoices/
└── cli/
```

## Cosmic Python / Hexagonal Layering

Keep dependency direction strictly **inward** (adapters depend on `src/lib/`; `src/lib/`
never imports FastAPI, Click, Typer, or framework globals):

1. **Domain Model (`models.py`, `errors.py`):** Pure Python dataclasses, value objects,
   enums, and business invariant methods with zero I/O or ORM base classes.
2. **Ports / Interfaces (`protocols.py`):** Structural `typing.Protocol` definitions for
   repositories, Unit of Work, external HTTP clients, and clocks.
3. **Service Layer (`service.py`):** Application use cases taking validated domain commands
   and a `UnitOfWork` / collaborator protocol, executing domain rules, and committing
   atomically. Completely agnostic of HTTP, CLI, or queue brokers.
4. **Infrastructure Adapters (`repository.py`, `api/`, `cli/`, `workers/`):** Concrete
   SQLAlchemy mappers/repositories, `httpx` clients, FastAPI routers, Click commands, and
   worker actors translating between wire formats and domain models.

### Explicit Composition Root (`bootstrap.py`)

Following *Architecture Patterns with Python*, avoid heavy magic DI containers that hide
wiring behind reflection or decorators. Wire concrete dependencies explicitly in one
composition root (`bootstrap.py` or FastAPI `lifespan`) using constructor injection or
`functools.partial`:

```python
from dataclasses import dataclass
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from lib.billing import BillingService
from lib.billing.repository import SqlAlchemyBillingUoW


@dataclass(frozen=True, slots=True)
class AppContainer:
    engine: AsyncEngine
    billing: BillingService


def build_container(database_url: str, *, gateway: PaymentGateway) -> AppContainer:
    engine = create_async_engine(database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    uow_factory = lambda: SqlAlchemyBillingUoW(session_factory)
    return AppContainer(
        engine=engine,
        billing=BillingService(uow_factory=uow_factory, gateway=gateway),
    )
```

## When To Use `uv` Workspaces vs. Isolated Packages

- **Use a `uv` workspace (`[tool.uv.workspace]`)** when a monorepo hosts multiple deployable
  services or libraries that share internal packages (`workspace = true`) and compatible
  third-party dependency constraints, benefiting from one root `uv.lock`.
- **Use separate standalone projects** when sub-projects require conflicting Python
  versions or mutually incompatible major versions of shared dependencies (e.g., an ML
  pipeline pinned to an older `numpy`/CUDA stack beside a modern web service) — a single
  universal workspace lock cannot reconcile conflicting graphs.
