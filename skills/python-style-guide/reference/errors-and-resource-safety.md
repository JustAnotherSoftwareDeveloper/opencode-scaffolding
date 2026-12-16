# Errors And Resource Safety

Enterprise Python makes failure modes explicit, preserves root-cause tracebacks, never
leaks raw infrastructure exceptions across domain boundaries, and guarantees deterministic
resource cleanup.

## Domain Exception Hierarchies

Define one base exception per domain capability (inheriting from `Exception`, never
`BaseException`), named with an `Error` suffix (per Google Python Style Guide, never
`FooExceptionError`). Attach structured attributes so callers and adapters can handle
failures programmatically without regex-parsing error messages:

```python
class BillingError(Exception):
    """Base error for all billing capability failures."""


class InsufficientFundsError(BillingError):
    """Raised when an account lacks funds to cover a charge."""

    def __init__(self, account_id: str, required_cents: int, available_cents: int) -> None:
        super().__init__(
            f"Account {account_id} needs {required_cents} cents, only {available_cents} available"
        )
        self.account_id = account_id
        self.required_cents = required_cents
        self.available_cents = available_cents


class PaymentGatewayUnavailableError(BillingError):
    """Raised when the external payment provider times out or rejects requests."""
```

- **Translate infrastructure exceptions at adapter boundaries:** Never let `asyncpg.PostgresError`,
  `httpx.TimeoutException`, or `botocore.exceptions.ClientError` leak unmapped into domain
  callers or HTTP handlers. Catch the specific infrastructure exception in the adapter and
  re-raise a domain exception with **`from err`**:

```python
try:
    response = await client.post("/charges", json=payload)
    response.raise_for_status()
except httpx.HTTPError as err:
    raise PaymentGatewayUnavailableError(f"Gateway call failed: {err}") from err
```

- **Use `from None` deliberately and rarely:** Only suppress the original traceback when
  intentionally translating a low-level lookup miss (such as `KeyError`) into a cleaner
  domain `NotFoundError` where the internal stack adds pure noise.
- **Use built-in exceptions for standard precondition violations:** Raise `ValueError` for
  invalid argument values, `TypeError` for wrong argument types, and `LookupError` /
  `KeyError` when implementing mapping protocols.
- **Never use `assert` for runtime input or security validation:** Running Python with `-O`
  strips all `assert` statements completely. Reserve `assert` for tests and unreachable
  internal invariants (or `typing.assert_never`).

## `ExceptionGroup`, `except*`, And `add_note()` (Python 3.11+)

- **`except*` for concurrent failure groups:** `asyncio.TaskGroup` raises `ExceptionGroup`
  when one or more child tasks fail. Handle specific sub-exceptions selectively with
  `except*` without accidentally swallowing unrelated sibling errors:

```python
try:
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(fetch_account(aid)) for aid in account_ids]
except* PaymentGatewayUnavailableError as eg:
    raise BillingError(f"{len(eg.exceptions)} gateway calls failed") from eg
```

- **Enrich failures without breaking types using `exc.add_note()`:** When catching and
  re-raising an exception across a loop or batch step, attach context via
  `err.add_note(f"while processing record_id={record.id}")` and bare `raise` instead of
  mutating `err.args` or wrapping unnecessarily.

## Exceptions vs. Explicit Union Return Types

- **Use domain exceptions** for unexpected failures, violated preconditions, I/O errors, and
  conditions where unwinding multiple call frames is the natural recovery path.
- **Use discriminated union return types (`Approved | Declined`, `Found | NotFound`)** for
  routine, expected business outcomes that every immediate caller *must* branch on. Static
  exhaustiveness (`assert_never`) forces callers to handle every branch explicitly.

## Deterministic Resource Safety

Never rely on garbage collection (`__del__`) to close files, sockets, locks, or DB
sessions:

- **Always use `with` / `async with`** for files, locks, connections, HTTP clients, and
  temporary directories.
- **Always specify `encoding="utf-8"`** on text file opens (`path.read_text(encoding="utf-8")`,
  `open(path, "w", encoding="utf-8")`) — default locale encodings vary across Linux, macOS,
  and Windows containers.
- **Prefer `pathlib.Path` over `os.path` string manipulation:** Use `Path` joins (`root /
  "data" / name`), `.read_text(encoding="utf-8")`, `.resolve()`, and `.is_relative_to()`.
- **Manage dynamic or multi-resource lifecycles with `ExitStack` / `AsyncExitStack`:**

```python
from contextlib import AsyncExitStack, asynccontextmanager
from collections.abc import AsyncIterator


@asynccontextmanager
async def open_pipeline(urls: list[str]) -> AsyncIterator[list[httpx.AsyncClient]]:
    async with AsyncExitStack() as stack:
        clients = [
            await stack.enter_async_context(httpx.AsyncClient(base_url=url, timeout=10.0))
            for url in urls
        ]
        yield clients
```

- **Write durable files atomically:** Write to a sibling temporary file in the **same
  directory** (same filesystem/mount) and atomically swap via `os.replace()`, unlinking
  the temp file on any `BaseException` (including `KeyboardInterrupt` / `CancelledError`):

```python
import os
import tempfile
from pathlib import Path


def atomic_write_text(dest: Path, content: str) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=dest.parent, prefix=".tmp-")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        os.replace(tmp_path, dest)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise
```

- **Never `return`, `break`, or `continue` inside a `finally:` block:** Doing so silently
  discards any active exception or `CancelledError` propagating out of the `try` block
  (Python 3.14 emits a `SyntaxWarning`, and Ruff `B012` flags it statically).
