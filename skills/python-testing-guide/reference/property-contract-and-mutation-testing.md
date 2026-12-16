# Property, Contract, And Mutation Testing

Example-based tests only verify the edge cases a developer thought to write. Combine
property-based testing, contract testing, and mutation testing to find unknown edge cases,
cross-service schema drift, and weak assertions.

## Property-Based Testing With Hypothesis

Use **Hypothesis** for parsers, serializers, financial/pricing math, permission engines,
normalization pipelines, and stateful data structures — anywhere universal invariants
should hold across thousands of generated inputs:

```python
from decimal import Decimal
from hypothesis import given, strategies as st

from lib.billing import apply_discount


@given(
    price=st.decimals(min_value=Decimal("0.00"), max_value=Decimal("100000.00"), places=2),
    rate=st.decimals(min_value=Decimal("0.00"), max_value=Decimal("1.00"), places=4),
)
def test_discounted_price_stays_within_bounds(price: Decimal, rate: Decimal) -> None:
    final = apply_discount(price, rate)
    assert Decimal("0.00") <= final <= price
```

- **High-leverage properties to test:**
  - **Round-trip:** `decode(encode(x)) == x` for serializers, config codecs, and DTOs.
  - **Idempotency:** `normalize(normalize(x)) == normalize(x)` and duplicate webhook/job
    application producing identical state.
  - **Oracle / model equivalence:** Comparing an optimized implementation or SQL query
    against a simple, obviously-correct reference model.
- **Stateful testing with `RuleBasedStateMachine`:** Model caches, repositories, state
  machines, or rate limiters as sequences of arbitrary operations (`@rule`) with
  `@invariant` assertions checked after every step. Note that `RuleBasedStateMachine`
  manages its own lifecycle — construct dependencies inside `initialize` / `__init__` or
  draw values via strategies rather than injecting function-scoped pytest fixtures directly.
- **CI profile tuning:** Register explicit Hypothesis profiles in `conftest.py`
  (`settings.register_profile("ci", max_examples=200, derandomize=True, deadline=None)` and
  `"dev"` with `max_examples=50`) so local runs stay fast while CI runs deeply and
  deterministically without flaky CPU-load deadline failures.

## Contract Testing (Protocols, OpenAPI, And Microservices)

- **Fake-vs-Real Protocol Contracts:** Parameterize one test module over both your
  in-memory `FakeRepository` and real `SqlAlchemyRepository` (against Testcontainers
  Postgres) to prove your fast unit-test fakes stay 100% faithful to production storage
  semantics (uniqueness constraints, sorting, pagination, error types).
- **OpenAPI Schema Fuzzing (`schemathesis`):** Point `schemathesis` at your FastAPI app's
  generated `/openapi.json` schema in CI to automatically fuzz every endpoint against its
  declared request/response schemas and catch unhandled `500` crashes, serialization bugs,
  and schema drift.
- **Consumer-Driven Microservice Contracts (`pact-python`):** When Python services consume
  or publish HTTP/message contracts across independently deployed teams, generate consumer
  Pact contracts in consumer CI and verify them against provider builds in provider CI —
  catching breaking wire changes without brittle shared staging environments.

## Mutation Testing (`mutmut`)

High line or branch coverage still allows weak assertions (tests that execute every line
without asserting outputs). Run **`mutmut`** periodically on critical domain capabilities
(`src/lib/billing/`, auth, pricing, validators):

```bash
uv run mutmut run --paths-to-mutate=src/lib/billing/
uv run mutmut results
uv run mutmut show <mutant_id>
```

Every **surviving mutant** (e.g., `mutmut` changed `>=` to `>` or `and` to `or` and tests
still passed) pinpoints either a missing boundary test or redundant dead logic. Treat
mutation testing as a targeted diagnostic on core domain packages rather than a slow
every-commit gate over boilerplate adapters.
