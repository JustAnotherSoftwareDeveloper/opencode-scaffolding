# Functions, Classes, And APIs

Design Python functions and classes so call sites read clearly, future extensions stay
backward compatible, and inheritance hierarchies stay flat.

## Ergonomic, Evolvable Function Signatures

- **Use keyword-only arguments (`*`) for optional parameters and booleans:** Positional
  booleans and multi-flag signatures (`export(data, True, False, 30)`) are unreadable and
  fragile. Require keyword passing after the primary subject(s):

```python
def export_report(
    records: Sequence[Record],
    dest: Path,
    *,
    include_headers: bool = True,
    timeout_seconds: float = 30.0,
) -> ExportSummary: ...
```

- **Use positional-only parameters (`/`) for obvious single-argument or pass-through APIs:**
  If a parameter name is an implementation detail (or a wrapper accepts arbitrary `**kwargs`
  that might collide with `self`/`data`), mark it positional-only (`def parse(raw: str, /)`).
  Once positional-only, renaming the parameter is no longer a breaking change.
- **Split boolean-mode functions instead of multiplexing:** If a function's behavior branches
  completely based on `is_dry_run` or `mode="full" | "delta"`, prefer two focused functions
  or an explicit enum/strategy parameter rather than boolean-flag soup.
- **Never use mutable default arguments:** Default to `None` and initialize inside the body
  (or use immutable `tuple[str, ...] = ()` / `frozenset()` when read-only):

```python
def collect_tags(extra: Sequence[str] | None = None) -> list[str]:
    tags = ["default"]
    if extra is not None:
        tags.extend(extra)
    return tags
```

## Pragmatic Composition Over Subclassing

Following Hynek Schlawack's pragmatic guidance, distinguish legitimate specialization from
fragile inheritance:

- **Subclass only when genuinely appropriate:**
  - Custom exception hierarchies (`class OrderNotFoundError(BillingError):`).
  - Framework extension points explicitly designed for subclassing (Pydantic `BaseModel`,
    SQLAlchemy `DeclarativeBase`, `Enum`, `Protocol`).
  - Genuine "is-a" specialization where Liskov Substitution strictly holds (and decorate
    every overridden method with `@override`).
- **Never subclass just to share helper code or build mixin towers:** Deep inheritance
  hierarchies and multi-mixin classes obscure attribute origins and create fragile base
  classes. Compose behaviors by injecting collaborators (`Protocol`s or plain functions)
  via `__init__` or dataclass fields.
- **Prefer plain functions over stateless single-method classes:** If a class has only
  `__init__` and one `execute()` method with no lifecycle state, a module-level function
  (or closure/partial from the composition root) is simpler, faster, and easier to test.

## Class Invariants: Equality, Hashing, Representations, And Properties

- **Keep `__eq__` and `__hash__` consistent:** If two objects compare equal (`a == b`),
  they must produce identical hashes (`hash(a) == hash(b)`). Mutable objects must not
  implement `__hash__` (`__hash__ = None`, which `@dataclass` handles automatically when
  `frozen=False`). Use `@dataclass(frozen=True, slots=True)` for hashable value objects.
- **Separate `__repr__` from `__str__`:** `__repr__` is for developers and debugging
  (unambiguous, ideally reconstructible, and **never exposing secrets**); `__str__` is for
  human display. Frozen dataclasses generate a clean `__repr__` automatically — set
  `repr=False` on sensitive fields (`api_token: str = field(repr=False)`).
- **Use `@property` only for fast, side-effect-free derived values:** Attribute access
  (`order.total`) should never perform network I/O, hit a database, or mutate state. Use an
  explicit method (`fetch_total()`, `compute_tax()`) whenever work is expensive or fallible.

## Backward-Compatible API Evolution And Deprecation

When changing an existing public library or internal shared package surface:

- **Add new optional parameters as keyword-only with safe defaults** so existing call sites
  keep working unchanged.
- **Use PEP 702 `@deprecated` (Python 3.13+ `warnings.deprecated`, or
  `typing_extensions.deprecated` on 3.11–3.12):** It emits both a static type-checker
  diagnostic (on calls, imports, and dunder usage) and a runtime `DeprecationWarning`:

```python
from warnings import deprecated


@deprecated("Use charge_invoice() with a Money value object instead.")
def charge_cents(customer_id: str, cents: int) -> None: ...
```

- **When calling `warnings.warn()` directly:**
  - Always pass `stacklevel=2` (or higher for wrapper helpers) so the warning points to the
    **caller's** line, not inside your library.
  - Know Python's default warning filter: `DeprecationWarning` is silenced outside
    `__main__` unless tests run with `filterwarnings = ["error"]` or `-W default`, whereas
    `FutureWarning` is visible to end users by default. Use `DeprecationWarning` for
    developer/library APIs and `FutureWarning` for end-user CLI/application behavior shifts.
