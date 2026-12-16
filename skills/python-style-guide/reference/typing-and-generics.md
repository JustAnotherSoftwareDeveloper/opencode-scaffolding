# Typing And Generics

Write static types that catch real bugs at refactoring time and document contracts cleanly
without fighting the type checker or littering `# type: ignore`.

## Modern Python 3.11–3.14 Typing Syntax

- **Use built-in generic syntax (PEP 585) and union syntax (PEP 604):** Write `list[str]`,
  `dict[str, int]`, `str | None`, and `collections.abc.Sequence[T]` instead of legacy
  `typing.List`, `typing.Dict`, `typing.Optional`, or `typing.Union`.
- **Use PEP 695 generics and `type` aliases on Python 3.12+:** Eliminate boilerplate
  `TypeVar` and `TypeAlias` declarations when `requires-python >= 3.12`:

```python
from collections.abc import Iterable, Sequence

type Headers = dict[str, str]


def first_or_none[T](items: Sequence[T]) -> T | None:
    return items[0] if items else None


class Repository[Entity, EntityId]:
    def get(self, entity_id: EntityId) -> Entity | None: ...
    def save(self, entity: Entity) -> None: ...
```

- **Target `object` instead of `Any` for unknown payloads:** `Any` silently disables type
  checking on every downstream operation (infectious unsoundness). Accept `object` (or
  `Mapping[str, object]`) for untrusted/unparsed data and narrow explicitly with
  `isinstance` or `TypeIs`.

## Variance Discipline And Container Parameters

`list[T]`, `dict[K, V]`, and `set[T]` are **invariant** because they are mutable. A
function accepting `list[Animal]` rejects `list[Dog]` even if the function only reads from
the list.

- **Accept abstract, covariant read-only interfaces in parameters:** Use `Iterable[T]`,
  `Sequence[T]`, `Mapping[K, V]`, or `Collection[T]` from `collections.abc` when you only
  read the container.
- **Return concrete types:** Return `list[T]`, `tuple[T, ...]`, or `dict[K, V]` so callers
  know exactly what operations the result supports.

## Structural Subtyping With `Protocol` (And Attribute Invariance)

Prefer `typing.Protocol` over nominal `abc.ABC` inheritance for dependency boundaries
(repositories, clocks, HTTP clients, payment gateways). Concrete implementations and
in-memory test fakes satisfy the protocol without coupling to a shared base class.

**Critical typing-spec gotcha:** Protocol attributes declared as plain annotations
(`timeout: float`) are **invariant** (read-write). A frozen dataclass or subclass with a
narrower attribute type fails structural checks unless the protocol declares a **read-only
`@property`**:

```python
from typing import Protocol


class Clock(Protocol):
    @property
    def timezone_name(self) -> str: ...  # Covariant read-only attribute
    def now_epoch_ms(self) -> int: ...
```

Use `@runtime_checkable` sparingly: `isinstance(obj, MyProtocol)` checks only attribute
names at runtime, **not** method signatures or parameter/return types.

## Precision Typing Idioms (PEP 698, 702, 705, 742)

- **`TypeIs` (PEP 742, Python 3.13+ / `typing_extensions`) over `TypeGuard`:** `TypeIs[T]`
  narrows **both** the `if` branch (to `T`) and the `else` branch (excluding `T`) soundly,
  whereas `TypeGuard[T]` cannot safely narrow the negative branch and allows unsound casts.

```python
from typing import TypeIs


def is_non_empty_str(value: object) -> TypeIs[str]:
    return isinstance(value, str) and len(value) > 0
```

- **`@override` (PEP 698, Python 3.12+ / `typing_extensions`):** Decorate every subclass
  method overriding a base method so renaming or deleting the base method becomes an
  immediate static type error instead of dead code.
- **`ReadOnly[T]` in `TypedDict` (PEP 705, Python 3.13+ / `typing_extensions`):** Mark
  immutable keys `ReadOnly[...]` so callers cannot mutate DTO fields and functions can
  safely accept narrower compatible dicts.
- **`Self` (PEP 673, Python 3.11+):** Use `-> Self` for fluent builders, factory
  `@classmethod`s, and `__enter__` methods instead of quoted forward references.
- **`Never` and `assert_never` (Python 3.11+):** Guard exhaustive `match`/`case` and
  `if`/`elif` chains over unions and enums so adding a new variant fails static checks
  everywhere it is unhandled.
- **`@overload` and `ParamSpec`:** Use `@overload` when a return type depends strictly on a
  `Literal` flag or input type (keep the runtime implementation signature clean and
  un-decorated). Use `ParamSpec` (or `[**P, R]` in 3.12+) for decorators so wrapped
  callables preserve exact parameter types and keyword names.
- **`NewType` for domain identifier safety:** `UserId = NewType("UserId", UUID)` prevents
  swapping `UserId` and `TenantId` with zero runtime allocation cost.

## Annotation Evaluation Models And `TYPE_CHECKING` Traps

Static annotations are **not enforced at runtime** (`NewType`, `Final`, `ReadOnly`,
`TypedDict`, `Protocol`, `Annotated`, and parameter annotations perform zero runtime
validation). Understanding how Python evaluates annotations prevents subtle runtime crashes:

- **Stock evaluation (Python ≤ 3.13):** Module/class/function annotations evaluate eagerly
  at definition time.
- **`from __future__ import annotations` (PEP 563, deprecated in 3.14):** Turns annotations
  into strings at runtime. Fast and avoids forward-reference quotes, **but breaks runtime
  annotation consumers** (Pydantic, FastAPI `Depends`, SQLAlchemy `Mapped`, `functools.singledispatch`)
  if a referenced symbol lives only inside `if TYPE_CHECKING:`.
- **Deferred evaluation (PEP 649 / 749, Python 3.14+):** Annotations evaluate lazily via
  `__annotate__` and `annotationlib`. Remember that inspecting untrusted annotations with
  `annotationlib` executes annotation expressions.
- **Rule of thumb:** Never put a type used by Pydantic models, FastAPI endpoints,
  SQLAlchemy `Mapped[...]` columns, or `@dataclass` runtime introspectors inside
  `if TYPE_CHECKING:`. Configure Ruff's `[tool.ruff.lint.flake8-type-checking]
  runtime-evaluated-base-classes` so `TC` rules respect those classes automatically.
