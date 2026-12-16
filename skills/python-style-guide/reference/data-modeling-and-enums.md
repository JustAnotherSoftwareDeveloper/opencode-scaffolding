# Data Modeling And Enums

Choose the simplest data representation that makes invalid states unrepresentable, keeps
core logic decoupled from I/O libraries, and avoids raw dictionary soup.

## The Boundary Pattern: Pydantic At The Edge, Dataclasses In The Core

A common anti-pattern in enterprise Python is passing Pydantic `BaseModel` or SQLAlchemy
ORM instances through every internal service function (causing serialization overhead and
tightly coupling business rules to framework base classes) — or worse, passing untrusted
`dict[str, Any]` across layers.

Use a clean two-tier split:

- **Untrusted Edges (HTTP, CLI, queues, env, files):** Validate once using **Pydantic v2**
  (or explicit schema validation) to parse, coerce/check, and reject malformed input fast.
- **Domain Core (`src/lib/<capability>/`):** Convert validated edge payloads into immutable,
  stdlib **`@dataclass(frozen=True, slots=True, kw_only=True)`** value objects and domain
  entities with zero framework imports.

```python
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Currency(StrEnum):
    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"


# Edge boundary DTO (API / queue / file input)
class CreateOrderRequest(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    customer_id: UUID
    amount: Decimal = Field(gt=Decimal("0"), max_digits=12, decimal_places=2)
    currency: Currency


# Core domain value object (pure stdlib, immutable, memory-efficient)
@dataclass(frozen=True, slots=True, kw_only=True)
class Money:
    amount: Decimal
    currency: Currency

    def __post_init__(self) -> None:
        if self.amount < Decimal("0"):
            raise ValueError(f"Money amount must be non-negative: {self.amount}")


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderCommand:
    customer_id: UUID
    total: Money
    received_at: datetime
```

## Pydantic v2 Performance And Contract Rules

Follow the official Pydantic v2 `pydantic-core` performance practices at application edges:

- **Use `model_validate_json()` directly on JSON bytes or strings:** Call
  `CreateOrderRequest.model_validate_json(raw_bytes)` instead of
  `CreateOrderRequest.model_validate(json.loads(raw_bytes))`. Single-pass Rust parsing
  avoids intermediate Python dictionary allocation.
- **Instantiate `TypeAdapter` once at module scope:** Creating `TypeAdapter(list[Item])`
  inside a request handler or loop rebuilds the underlying Rust validation schema on every
  call. Bind it once as a module constant (`_ITEM_LIST = TypeAdapter(list[Item])`).
- **Be explicit about `ConfigDict`:**
  - `extra="forbid"` rejects unknown fields on strict internal/command contracts (use
    `extra="ignore"` only when consuming evolving external webhooks you do not control).
  - `frozen=True` prevents post-validation mutation and enables hashing.
  - `strict=True` (model-wide or per-`Field(strict=True)`) disables lax type coercion when
    upstream types are controlled, failing fast and avoiding coercion overhead.
- **Keep hot-path constraints in Rust:** Prefer declarative `Field(ge=0, max_length=128,
  pattern=...)` and `Annotated` constraints over Python `mode="wrap"` or `mode="before"`
  validators, which context-switch back out of `pydantic-core` into Python.
- **Reserve `SecretStr` for actual secrets:** Apply `SecretStr` at config/credential
  boundaries (not high-throughput internal fields) and remember its masking is local to
  Pydantic representations — once `.get_secret_value()` is called, it is a plain `str`.

## Enums And Algebraic Data Types

Never use raw magic strings (`"pending"`, `"paid"`) or bare integers (`0`, `1`, `2`) for
closed finite domains:

- **`StrEnum` (Python 3.11+):** Default for wire-serialized string states (`status`,
  `role`, `currency`, `event_type`). Compares directly with `str` and serializes cleanly to
  JSON without custom encoders.
- **`IntEnum`:** Use only when an external integer ABI demands it (for example, CLI
  `ExitCode(IntEnum)` or protocol wire opcodes).
- **`Enum` with `auto()`:** Use for purely internal symbolic states that must *not*
  accidentally compare equal to strings or integers.
- **`Flag` / `IntFlag`:** Use for composable bitmask permissions or feature flags.
- **Discriminated unions for state machines and results:** Pair a `Literal` tag field with
  frozen dataclasses (or Pydantic `Field(discriminator="kind")`) and check exhaustiveness
  with `typing.assert_never` inside `match`/`case`:

```python
from dataclasses import dataclass
from typing import Literal, assert_never


@dataclass(frozen=True, slots=True)
class Approved:
    kind: Literal["approved"] = "approved"
    auth_code: str = ""


@dataclass(frozen=True, slots=True)
class Declined:
    kind: Literal["declined"] = "declined"
    reason: str = ""


type PaymentDecision = Approved | Declined


def format_decision(decision: PaymentDecision) -> str:
    match decision:
        case Approved(auth_code=code):
            return f"approved:{code}"
        case Declined(reason=reason):
            return f"declined:{reason}"
        case _:
            assert_never(decision)
```

## Choosing Between `dataclass`, `TypedDict`, `NamedTuple`, And Pydantic

- **`@dataclass(frozen=True, slots=True, kw_only=True)`:** Default for internal domain
  models, commands, events, and value objects. Use `field(default_factory=...)` (never
  mutable defaults) and `dataclasses.replace(obj, ...)` for immutable updates.
- **`TypedDict` (with `Required`, `NotRequired`, `ReadOnly` from PEP 705):** Use when an
  API genuinely requires a plain `dict` (JSON-like patch payloads, ASGI `scope` dicts,
  third-party SDK kwargs) and you want static key checking without wrapper allocation.
- **`NamedTuple`:** Use for tiny, fixed-position tuple records (`Coordinate`, `ByteRange`)
  that benefit from tuple unpacking and zero-overhead immutability.
- **Pydantic `BaseModel` / `TypeAdapter`:** Use strictly at untrusted I/O boundaries,
  OpenAPI schemas, and startup configuration (`pydantic-settings`).

## Precision Types: Money, Time, And Identifiers

- **Money and exact decimals:** Always represent currency and financial math with
  `decimal.Decimal` (constructed from `str` or integer minor units like cents, never
  `Decimal(0.1)` from a `float`). Never compute currency with binary `float`.
- **Timezone-aware timestamps:** Always construct UTC timestamps with
  `datetime.now(UTC)` (Python 3.11+, enforced by Ruff `DTZ`). Never use naive
  `datetime.now()` or deprecated `datetime.utcnow()`. Reject naive datetimes at boundaries.
- **Opaque domain IDs:** Wrap primitive `UUID` or `str` IDs in `NewType` (`UserId =
  NewType("UserId", UUID)`) or small value objects so `charge(order_id, user_id)` cannot
  silently swap arguments.
