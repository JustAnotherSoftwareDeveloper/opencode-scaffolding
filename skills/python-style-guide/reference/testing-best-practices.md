# Testing Best Practices (Code Level)

Code-level craft for writing clear, deterministic, high-signal `pytest` tests that catch
real regressions without coupling to private implementation details. (For high-level test
pyramids, Testcontainers, `pytest-xdist`, `pytest-asyncio` 1.x loop scopes, Hypothesis, and
coverage architecture, load `python-testing-guide -> reference/test-architecture-and-layers.md`,
`python-testing-guide -> reference/async-and-parallel-testing.md`, and
`python-testing-guide -> reference/coverage-and-ci-verification.md`.)

## Structure And Naming: Behavior Over Implementation

- **Name tests after the observable contract, not internal method names:**
  `test_charge_declines_when_balance_is_insufficient` tells a reviewer what broke;
  `test_process_2` or `test_calls_gateway_post` tells them nothing.
- **Follow clear Arrange-Act-Assert (AAA) separation:** Keep setup concise (use factories
  or local helpers), invoke **one** observable action, and assert the complete contract
  outcome (returned value, mutated state, emitted event, or raised exception).
- **Avoid assertion-free "smoke" tests:** Calling a function and checking only `assert
  result is not None` or `assert len(items) > 0` lets silent logic bugs pass. Assert exact
  expected domain values and invariants.
- **Keep logic out of test bodies:** Tests should have zero complex loops, conditionals, or
  re-implemented production formulas. Compute expected values independently from the
  specification, not by copying the production algorithm into the test.

## Narrow `pytest.raises` And Error-Identity Assertions

Keep **only the single statement expected to raise** inside `with pytest.raises(...)`.
Putting setup code inside the `with` block silently passes if setup raises the same
exception type:

```python
# Good: narrow scope + structured error attribute assertion
def test_charge_rejects_insufficient_balance() -> None:
    account = make_account(balance_cents=500)

    with pytest.raises(InsufficientFundsError) as exc_info:
        charge_account(account, amount_cents=1_200)

    assert exc_info.value.required_cents == 1_200
    assert exc_info.value.available_cents == 500
    assert account.balance_cents == 500  # State unchanged on failure
```

- Follow the error-identity ladder: assert the **exact exception class** first, then
  structured attributes or error codes, and use `match=r"..."` only when wording is part of
  the public contract (never brittle full-sentence regexes).
- Assert expected warnings explicitly with `with pytest.warns(DeprecationWarning, match=...)`.

## Verified Fakes And Safe Doubles (Don't Mock What You Don't Own)

Following Hynek Schlawack's testing philosophy, heavy `unittest.mock` call-order assertions
couple tests to private implementation details while letting real integration drift pass:

- **Never mock third-party libraries you don't own** (`boto3`, `requests`, `asyncpg`,
  `sqlalchemy.Session` internals). Wrap external systems behind your own `Protocol` adapter
  and test domain logic against a lightweight **in-memory fake** that implements that
  protocol (and run the same contract test suite against both the fake and the real
  adapter).
- **When a mock or spy is genuinely needed on your own boundary, always use
  `create_autospec(..., instance=True)` or `spec_set=True`:** Plain `MagicMock()` silently
  accepts misspelled methods (`mock.assret_called_once()`) and wrong argument signatures.
  `create_autospec` fails immediately if the real callable's signature changes.
- **Beware the `monkeypatch.setattr` import-binding trap:** Patch where the symbol is
  **looked up**, not where it is defined. If `service.py` executes
  `from lib.clock import utc_now`, patching `lib.clock.utc_now` does nothing to
  `service.py` — you must patch `lib.billing.service.utc_now` (or better, inject `Clock`
  via constructor DI so no monkeypatching is needed at all).

## Fixtures And Safe Parametrization

- **Prefer plain factory helpers over deep fixture chains** for creating test data
  (`make_order(status=OrderStatus.PAID)`). Use fixtures for lifecycle resources (`tmp_path`,
  DB sessions, clients) that need setup/teardown.
- **Beware pre-`yield` fixture leaks:** If a `yield` fixture acquires two resources and the
  second acquisition raises *before* `yield`, pytest does **not** run teardown after
  `yield` — the first resource leaks. Wrap multi-resource setup in `ExitStack` or split
  into separate single-resource fixtures:

```python
@pytest.fixture
def isolated_workspace(tmp_path: Path) -> Iterator[Path]:
    with ExitStack() as stack:
        lock = stack.enter_context(acquire_lock(tmp_path / ".lock"))
        workspace = stack.enter_context(prepare_dir(tmp_path / "work"))
        assert lock.held
        yield workspace
```

- **Never share mutable objects across `@pytest.mark.parametrize` cases:** Lists, dicts, or
  mutable instances defined directly in the `@pytest.mark.parametrize(...)` argument table
  are constructed once at collection time and reused across retries or related tests. Pass
  immutable inputs (tuples, primitives, frozen dataclasses) or callables/factories, and
  label complex cases with `pytest.param(..., id="...")` so failure output is immediately
  readable:

```python
@pytest.mark.parametrize(
    ("raw_amount", "expected_cents"),
    [
        pytest.param("0.00", 0, id="zero"),
        pytest.param("12.34", 1234, id="two-decimals"),
        pytest.param("100", 10000, id="whole-dollars"),
    ],
)
def test_parse_amount_to_cents(raw_amount: str, expected_cents: int) -> None:
    assert parse_amount_to_cents(raw_amount) == expected_cents
```
