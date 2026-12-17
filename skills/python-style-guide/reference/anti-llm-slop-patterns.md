# Anti-LLM-Slop Patterns

Reject these recurring AI-generated Python failure modes during authoring and code review.
Every bad example below represents a real production bug class; use the enterprise
replacement every time.

## 1. Untyped `dict[str, Any]` Propagation

- **Bad (slop):** Passing raw `dict[str, Any]` across 5 modules, reading keys via
  `payload.get("user", {}).get("id")` with silent `None` corruption.
- **Good (enterprise):** Validate untrusted JSON once at the edge with Pydantic v2
  (`Model.model_validate_json(raw)`) and pass frozen slotted dataclasses and `StrEnum`s
  inside `src/lib/`.

## 2. Catch-All Swallow (`except Exception: return None`)

- **Bad (slop):**
  ```python
  try:
      return await gateway.charge(order)
  except Exception as e:
      logger.error(f"Charge failed: {e}")
      return None  # Caller treats outage as normal empty result
  ```
- **Good (enterprise):** Catch the specific infrastructure error at the adapter, translate
  to a typed domain exception with `raise PaymentGatewayUnavailableError(...) from err`,
  and let the boundary handler log once with `exc_info=True` and return an explicit failure
  status/exit code.

## 3. Pydantic Models And ORM Entities Everywhere

- **Bad (slop):** Passing SQLAlchemy ORM models straight into FastAPI responses (risking
  `MissingGreenlet` lazy loads and leaking internal DB columns) or instantiating Pydantic
  `BaseModel` inside tight inner domain loops.
- **Good (enterprise):** Boundary Pattern — Pydantic `*Create`/`*Response` DTOs at HTTP/CLI
  edges, SQLAlchemy ORM models strictly inside repository adapters, and pure stdlib
  `@dataclass(frozen=True, slots=True)` in the domain core.

## 4. God Modules, `utils.py`, And Premature Java Ceremony

- **Bad (slop):** Either cramming 900 lines of parsing, HTTP, DB, and CLI formatting into
  `main.py`/`utils.py`, **or** inventing `AbstractOrderServiceFactoryImpl` + 1-method
  wrapper classes around every function.
- **Good (enterprise):** Capability packages (`src/lib/<capability>/`) split into small
  focused modules (~50–250 lines: `models.py`, `service.py`, `repository.py`) with an
  explicit `__init__.py` facade (`__all__`), plain functions where state isn't needed, and
  `typing.Protocol` only at real I/O or swappable seams.

## 5. Per-Request Clients Without Timeouts

- **Bad (slop):** Creating `async with httpx.AsyncClient() as client:` inside every request
  handler with default or missing timeouts (exhausts sockets/ephemeral ports and hangs
  workers forever when a downstream stalls).
- **Good (enterprise):** Create one shared `httpx.AsyncClient(timeout=httpx.Timeout(connect=5.0,
  read=15.0, write=5.0, pool=5.0))` in application `lifespan` on `app.state` (or CLI
  composition root) and inject it via `Protocol` / `Depends`.

## 6. Module-Level Global Mutable State In Services

- **Bad (slop):** `engine = None` mutated via `global engine` in startup hooks or
  unbounded `@functools.lru_cache` on request-scoped or high-cardinality keys (leaks memory
  and breaks parallel tests).
- **Good (enterprise):** Bind engines, pools, and clients to `app.state` in `lifespan` or
  wire them in a single `bootstrap.py` composition root; cap every in-memory cache with an
  explicit `maxsize`/TTL (`cachetools.TTLCache`) or external Redis.

## 7. Precision & Timezone Hazards (`float` Money, Naive `datetime`)

- **Bad (slop):** `total = round(price * 1.07, 2)` using binary `float`, or
  `datetime.now()` / `datetime.utcnow()` producing timezone-naive timestamps.
- **Good (enterprise):** `Decimal` (from string or integer minor units) with explicit
  rounding modes (`ROUND_HALF_EVEN`) for money, and `datetime.now(UTC)` everywhere (enforced
  by Ruff `DTZ`).

## 8. Fake Unit Tests Mocking The Unit Under Test

- **Bad (slop):** Patching internal methods of the service under test or `MagicMock()`-ing
  `sqlalchemy.AsyncSession.execute` and asserting `mock.execute.assert_called_once()`,
  yielding 100% coverage that still crashes in production.
- **Good (enterprise):** Test pure domain logic directly without mocks, use verified
  in-memory fakes for repository protocols in unit tests, and run real Postgres
  (Testcontainers + savepoint rollback) or `respx` HTTP boundary tests for adapters.

## 9. Commented-Out Dead Code, Noisy Docstrings, And Stale Comments

- **Bad (slop):** Leaving old implementations commented out *"just in case"*, narrating
  obvious lines (`# increment counter by 1`), copying every PEP 484 type into verbose
  multi-paragraph docstrings on private helpers, adding `# end if` / `# end for` closing
  annotations, or writing `"""This function does X."""` as a docstring opener (house rule
  enforced when Ruff `D404` is re-enabled via `extend-select`; the Google convention
  disables `D404`).
- **Good (enterprise):** Trust git history and delete dead code (Ruff `ERA001`). Write
  Google-style docstrings with imperative summary lines (house convention — Google allows
  descriptive or imperative summaries consistent within a file), `Args:`/`Returns:`/`Raises:`
  sections that add semantic constraints beyond the type annotations, and never repeat
  types inside docstrings. Comment only non-obvious *why* invariants, workarounds with
  tracking references, and performance-sensitive justifications. See
  [Docstrings And Comments](docstrings-and-comments.md) for the full rubric.
