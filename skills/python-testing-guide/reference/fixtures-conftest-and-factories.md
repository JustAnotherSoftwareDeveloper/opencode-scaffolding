# Fixtures, Conftest, And Factories

Keep fixtures strictly for resource lifecycle management and delegate test-data creation to
typing-aware object factories so schema changes update in one place instead of breaking
hundreds of test files.

## `conftest.py` Layering And Scope Discipline

- **Flat, vertical `conftest.py` hierarchies:** Place only truly universal fixtures in root
  `tests/conftest.py`; place database/container fixtures in `tests/integration/conftest.py`
  so running `pytest tests/unit/` never imports SQLAlchemy, Docker, or Testcontainers.
- **Avoid fixture spaghetti:** Never build 5-layer horizontal webs where Fixture A depends
  on B, C, D, and E to silently mutate shared state. Keep each fixture single-purpose with
  explicit return types.
- **Narrowest scope by default:**
  - `scope="function"` (default) for everything mutable (DB sessions, fake repos, HTTP
    mocks, `tmp_path`, app instances).
  - `scope="session"` strictly for heavy, immutable infrastructure (Docker Testcontainers,
    one-time Alembic schema migration, compiled static schemas).
- **Use `autouse=True` sparingly:** Reserve `autouse=True` for invisible safety rails
  (resetting `structlog.contextvars`, blocking accidental real outbound sockets, seeding
  PRNGs). Never use `autouse=True` to secretly populate domain data that tests rely on.
- **Always use `yield` fixtures (and guard multi-resource setup):** Teardown after `yield`
  executes in reverse fixture dependency order. If a fixture acquires multiple resources
  before `yield`, wrap them in `contextlib.ExitStack` / `AsyncExitStack` so a failure on
  the second resource still closes the first.

## Object Factories (`polyfactory` And `factory_boy`)

Hardcoded JSON blobs and copied 20-field dataclass constructors in every test become a
maintenance nightmare the moment you add one required field to a model.

Use **`polyfactory`** (typing-native, first-class support for Python `dataclasses`,
Pydantic v2 `BaseModel`, `TypedDict`, and SQLAlchemy models) or **`factory_boy`** (strong
SQLAlchemy ORM persistence hooks) to generate valid domain objects with explicit overrides
for only the fields relevant to the test:

```python
from polyfactory.factories.dataclass_factory import DataclassFactory
from polyfactory.factories.pydantic_factory import ModelFactory

from api.schemas.billing import CreateOrderRequest
from lib.billing.models import Invoice, InvoiceStatus


class InvoiceFactory(DataclassFactory[Invoice]):
    __model__ = Invoice
    status = InvoiceStatus.PENDING


class CreateOrderRequestFactory(ModelFactory[CreateOrderRequest]):
    __model__ = CreateOrderRequest


# In a test — only the test-relevant field is stated explicitly:
def test_paid_invoice_cannot_be_cancelled() -> None:
    invoice = InvoiceFactory.build(status=InvoiceStatus.PAID)
    with pytest.raises(InvoiceAlreadyPaidError):
        cancel_invoice(invoice)
```

- **Keep factories deterministic:** Seed `Factory.seed_random(0)` (or bind to pytest's
  random seed) when reproducible failure reproduction matters, and never bake business-rule
  violations into factory defaults (let each test override the specific invalid field).
- **Separate build (in-memory) from create (DB-persisted):** Unit tests call
  `InvoiceFactory.build(...)` with zero DB I/O; integration tests persist via an explicit
  repository/UoW helper (`await persist_invoice(session, invoice)`).

## Low-Churn Snapshot And Golden Testing

Use snapshot/golden tests (`syrupy` or explicit fixture files under `tests/golden/`)
**only** for genuinely rich serialized outputs (rendered Markdown, CLI help/JSON output,
generated SQL/OpenAPI specs, compiler IR) where asserting every byte inline is unreadable:

- Normalize volatile fields (timestamps, UUIDs, temp paths) before comparing snapshots.
- Never approve snapshot updates (`--snapshot-update`) blindly without reviewing the exact
  diff — unreviewed snapshot updates turn regression suites into rubber stamps.
