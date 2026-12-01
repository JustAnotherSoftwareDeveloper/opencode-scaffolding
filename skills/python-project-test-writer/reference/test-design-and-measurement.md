# Test Design And Measurement

This page answers three questions about one Python test: where its expected value comes from,
what a test double proves about the boundary it replaces, and whether its assertion would fail
on a wrong result. The subject is test files, fixtures, and helpers in an existing Python 3.11+
project. It refuses the adjacent questions of why a case was not collected, which copy of the
code the run imported, what state a fixture shared between cases, what a coverage percentage
counts, and why a percentage moved; collection, import mode, fixture lifetime, and coverage
interpretation are owned by [Collection, Isolation, And Coverage](collection-isolation-and-coverage.md),
not restated here.

Design is decided from the contract rather than from a report. A green suite and a high
percentage are both statements about what happened during a run; neither states what the test
promised, and neither can distinguish an assertion that compares a promised result from one
that accepts any value. The three design questions are therefore settled by reading the
promised behavior, and only then checked against the run's evidence.

## Ordered Inventory

1. The provenance of an expected value, and the change detector that a copied expectation
   produces.
2. Why an annotation is not an oracle, and what a runtime test can and cannot establish about
   one.
3. The two rejection-assertion forms, and the identity ladder that keeps a rejection from
   passing for the wrong reason.
4. What a double proves, what it leaves untested, the boundary question that decides its use,
   and the record a double test owes.
5. The weak assertion forms, one covered-branch contrast, and the rule that assertion count is
   not assertion strength.
6. The difference between executed and checked, and where check scope is answered.
7. The identity of a parametrized case, including marks that attach to a single instance.
8. The evidence a pass supports, the handoff a design defect requires, and the diagnostics each
   distinction predicts.

## Where The Expected Value Comes From

An oracle is the rule that decides whether an observed result is correct. Derive it from the
requested behavior and the established contract: a documented behavior, a published type or
schema, an accepted specification, or an authorized description of the requested outcome. State
the source next to the expectation so a reader can tell a contract check from a characterization
of current behavior. This is a design rule and holds independently of the runner; the examples
on this page assume pytest 9.2.0.

An expectation copied from the implementation's current output records what the code does today.
It keeps passing when the contract is wrong, fails when a correct implementation changes, and
turns the test into a change detector:

```python
def test_formats_total():
    # The expectation was copied from the current output, not from the contract.
    assert format_total(Decimal("10.00")) == "10.00"
```

If the contract promises two decimal places, the expectation coincides with the contract, but
nothing on the page shows that it came from the contract and not from the current output. If the
contract promises the shortest representation, the correct result is `"10.0"`, and this test fails
on a correct implementation while passing on today's. Provenance is the part a green bar cannot
supply. A characterization test is legitimate when its purpose is to record current behavior and
that purpose is stated; it is not evidence that the behavior is the promised one.

An annotation is not an oracle. In this example the implementation returns the string `"12"` while
the annotation advertises two integer inputs and an integer result, so the advertised contract and
the observed result disagree. A test of the returned value reports only what the run produced:

```python
def add(left: int, right: int) -> int:
    return left + right


def test_add_accepts_strings():
    # The run returns the string "12"; the annotation advertises int inputs and an int result.
    assert add("1", "2") == "12"
```

The call is type-incorrect against that contract and the assertion is true. Using the annotation as
the oracle would mean asserting that `add` rejects the strings, which this test cannot show. The
check that would compare the call with the annotation is a separate program, described under
[Executed Versus Checked](#executed-versus-checked).

## Rejection Assertions And Error Identity

For a successful operation, assert the promised value or the externally visible effect. For a
rejected operation, assert the documented exception or result error shape, plus any separate
guarantee such as "no message was sent". Rejecting establishes only the error outcome, so a
side-effect guarantee needs its own assertion.

A rejection assertion is easy to widen by accident, because setup can fail in the same shape as
the operation. In pytest 9.2.0, keep only the action expected to raise inside `pytest.raises`, and
establish the fixture before the block
([pytest 9.2.0 assertions](https://github.com/pytest-dev/pytest/blob/9.2.0/doc/en/how-to/assert.rst)):

```python
# Broad: the setup runs inside the block, so a setup error satisfies the check.
def test_rejects_unknown_currency():
    with pytest.raises(ValueError):
        settings = load_settings("config/example.toml")  # may raise ValueError
        convert(settings, amount=Decimal("10"), currency="XYZ")


# Narrow: the fixture is established first, and the guard names the promise.
def test_rejects_unknown_currency(settings):
    with pytest.raises(UnknownCurrency) as caught:
        convert(settings, amount=Decimal("10"), currency="XYZ")
    assert type(caught.value) is UnknownCurrency
    assert caught.value.currency == "XYZ"
```

The broad form passes when `load_settings` rejects for any reason, including a malformed file the
test never intended to exercise, so it establishes nothing about the conversion path it names.
The narrow form creates the fixture first, so the only remaining source of an exception inside the
block is the call under test; the test fails if that call returns instead of raising, and it also
fails on the assertions that follow when the raised error is not the promised one. Both forms use
the same documented `pytest.raises` mechanism; the difference is what surrounds it.

The error identity is chosen from the contract, in this order:

1. **Documented exception class.** This is the first stable identity. `pytest.raises` matches the
   named class or any subclass, in the same way an `except` clause does, so an unexpected
   subclass passes a class-level guard.
2. **Exact type, where the contract promises one class.** When a subclass must fail, compare
   `type(caught.value) is UnknownCurrency` or `caught.type is UnknownCurrency`; the subclass
   tolerance is then narrowed deliberately rather than by accident.
3. **Documented error code or attribute.** When the contract names a code, field, or reason, assert
   that value on the raised error instead of matching prose.
4. **Message text, only where the wording is caller-facing contract.** pytest's `match` argument
   applies `re.search` to the exception text, so an unanchored pattern matches an incidental
   substring; anchor it when the whole message is promised. PEP 678 notes are also searched
   ([pytest 9.2.0 assertions](https://github.com/pytest-dev/pytest/blob/9.2.0/doc/en/how-to/assert.rst)).
5. **A returned error shape, when rejection is modeled as a value.** Assert the shape and its
   documented fields; an exception assertion is not a substitute.

Messages that are not promised stay out of the oracle; freezing incidental wording makes the test
fail on an editorial change and proves nothing about the rejection. A project running another
framework has an equivalent assertion form, but pytest's subclass matching and search semantics do
not transfer to it.

## What A Double Proves, And What It Leaves Untested

A double substitutes one collaborator at a seam the test controls. It records the arguments the
code passed, returns a response the test chose, and counts how often the seam was used. What it
proves is an interaction inside the process under test: this code called that seam, with those
arguments, and handled the response the double supplied. That is evidence about the caller —
argument construction, control flow, and response handling — and it is deterministic because the
test owns the collaborator's answers.

The double cannot prove what the real collaborator does after the call leaves the seam. It does
not prove request framing, header construction, body encoding, connection handling, filesystem or
database semantics, clock behavior, or retry and timeout handling. Nor does it prove that the real
dependency behaves as the double claims: a double encodes the test author's belief about the
contract, so a wrong belief yields a passing test against a system that would reject the call.

The deciding question is which boundary the contract names. When the contract is a caller-visible
result reached through an injected interface, a double can be sufficient evidence and is the more
deterministic choice. When the contract is about what crosses a serialization, wire, filesystem, or
process boundary, the double is silent on exactly that claim, and some assertion has to observe a
real boundary. The two checks are complementary; neither is more rigorous by category.

A worked double and its one real-boundary check:

```python
class RecordingTransport:
    def __init__(self):
        self.calls = []

    def send(self, request):
        self.calls.append(request)
        return Delivery(accepted=True)


def test_confirmation_sends_one_receipt():
    transport = RecordingTransport()

    confirm_order(transport, order=Order(id="A-1", total=Decimal("12.50")))

    assert [call.path for call in transport.calls] == ["/v1/receipts"]
    assert transport.calls[0].body == {"order_id": "A-1", "total": "12.50"}


def test_receipt_body_decodes_as_json(tmp_path):
    body = receipt_body(order=Order(id="A-1", total=Decimal("12.50")))
    path = tmp_path / "receipt.json"
    path.write_text(body, encoding="utf-8")

    assert json.loads(path.read_text(encoding="utf-8")) == {
        "order_id": "A-1",
        "total": "12.50",
    }
```

The first test establishes that the seam received one call on `/v1/receipts` with the promised
body mapping. It establishes nothing about the bytes a real transport would build from that
mapping. The second test crosses two real boundaries — the filesystem and a JSON parser — and establishes
that the encoded body is valid JSON with the decimal as a string. That is the encoding half of the
same seam: the first test asserted the mapping handed to the seam, and the second asserted what
that mapping becomes when encoded. It still does not establish transport framing, content-type,
authentication, or server acceptance.

Record the replaced boundary with the test, because a green suite that names no boundary reads as
if the real dependency had been exercised:

```text
Double: transport.send
Proves: one call, path, and body mapping built by the caller
Not checked: JSON encoding, content type, auth header, server acceptance, retry
Real boundary checked: receipt_body output decodes with json.loads
```

In Python the seam is usually a module attribute or an injected object. `monkeypatch.setattr`
replaces the binding on the object it is given, and pytest 9.2.0 undoes supported changes after
the requesting test or fixture
([pytest 9.2.0 monkeypatch](https://github.com/pytest-dev/pytest/blob/9.2.0/doc/en/how-to/monkeypatch.rst)).
Code that imported a name earlier with `from module import name` holds its own reference to the
original object, so patching the defining module does not change that consumer's local binding;
patch the reference the code under test actually looks up. Substituting a module through the
import cache carries the same limit; the reference runtime page states those mechanics under its
`__init__.py Execution And The Module Cache` section.
A double for the filesystem is unusual; `tmp_path` in pytest 9.2.0 is a real per-test directory
([pytest 9.2.0 temporary paths](https://github.com/pytest-dev/pytest/blob/9.2.0/doc/en/how-to/tmp_path.rst)),
and a local socket or a subprocess is a real boundary when the contract is about framing or
process behavior.

Which mocking facilities a runner provides, and how they behave, is runner- and version-specific.
Establish it from the installed runner's documentation; this page sets no mocking style, no mock
prohibition, and no unit-to-integration ratio.

## Assertion Strength

Coverage counts execution of measured items; an assertion compares a computed value with an
expected one. These are different observations of the same run, and a run can satisfy the first
while failing the second. A weak assertion accepts a value that violates the contract, so the line
enters the numerator, the suite is green, and no coverage report distinguishes it from a line
whose assertion would fail on a wrong result.

Weak forms on Python test cases share that property:

- `assert result` or `assert result is not None`, where the contract promises a value.
- `assert len(rows) > 0` without checking the rows themselves, their order, or their fields.
- `assert isinstance(result, dict)` without the promised keys and values.
- `assert transport.calls` or `assert len(transport.calls) == 1` without the arguments or body
  the contract fixes.
- A test that passes because the call did not raise, which is a branch reached rather than a
  result compared.
- An expectation copied from the implementation's current output.
- `match=` text that is not promised, or an unanchored pattern that matches incidentally.
- A truthy return value from the test function, which pytest 9.2.0 does not turn into an
  assertion.

A covered branch shows the difference:

```python
def apply_discount(subtotal, member):
    rate = Decimal("0.10") if member else Decimal("0")
    return (subtotal * (1 - rate)).quantize(Decimal("0.01"))


# Weak: reaches the member branch, passes for any Decimal result.
def test_member_branch_runs():
    assert isinstance(apply_discount(Decimal("100.00"), True), Decimal)


# Contract: the same branch is compared with the promised amount.
def test_applies_ten_percent_member_discount():
    assert apply_discount(Decimal("100.00"), True) == Decimal("90.00")
    assert apply_discount(Decimal("100.00"), False) == Decimal("100.00")
```

Both tests execute the discount branch, so a line-coverage report counts both; that report cannot
distinguish them. The reference coverage page states that measurement bound under its three-claims
section.
The first test passes for a five percent rate, a negative total, or an inverted condition that
still returns a `Decimal`. The second fails as soon as the promised amount changes. The assertion
library is a project convention; the decisive part is the comparison with the contract's value.

Assertion count is not assertion strength. Several weak assertions can be weaker than one
whole-result comparison, and one comparison of a returned object can cover several promised fields
at once. Judge a test by the contract points its assertion can detect, not by how many assertion
calls it contains, and introduce no assertion-count target as incidental test work.

## Executed Versus Checked

For pytest 9.2.0, collection, assertion rewriting, import, execution, and type checking are
separate behaviors. A passing run establishes that the assertions in the executed items held under
that invocation, configuration, and interpreter. It does not establish that any file type-checks.

In pytest 9.2.0, assertion rewriting changes failure detail, not pass or fail semantics; which
modules pytest rewrites is a collection question stated at
[Collection, Isolation, And Coverage](collection-isolation-and-coverage.md#capture-layers-and-assertion-rewriting).

A runtime pass and a type check answer different questions:

```python
def format_quantity(quantity: int) -> str:
    return f"{quantity}"


def test_format_quantity_runs():
    assert format_quantity("12") == "12"
```

Under pytest 9.2.0 the call executes, the f-string produces `"12"`, and the test passes; a checker
reading the `int` parameter rejects the same call. A test that passes is evidence that this program
ran these values, not that the annotated contract holds.

A runtime pass does not establish that the call matches the annotation; the program that examines
the annotation is a separate checker, and its coverage is a separate question.

What a green checker result covers, including unannotated bodies, `Any`, unresolved imports, and
suppression scope, is stated in the reference quality page's `A Green Exit And The Selected Program`
section. Report executed and checked as two separate outcomes; a run that was not type-checked says
so.

## Parametrized Identity And Per-Instance Marks

Parametrization is useful when cases share an action and an assertion shape. pytest 9.2.0 passes
the parameter objects through as they are; it does not copy a list or dictionary for each
invocation
([pytest 9.2.0 parametrization](https://github.com/pytest-dev/pytest/blob/9.2.0/doc/en/how-to/parametrize.rst)).
The oracle therefore has to account for object identity:

```python
shared_options = {"attempts": 0}


@pytest.mark.parametrize("options", [shared_options, shared_options])
def test_first_attempt(options):
    assert options["attempts"] == 0
    options["attempts"] += 1
```

The first instance mutates the object the second instance receives, so the second instance's
expectation is false before its action runs and the failure reports a "second attempt" that the
test never constructed. Prefer immutable input descriptions, or build mutable state inside the
case; do not copy blindly when shared identity is itself the behavior under test.

A parametrized case is a separate test instance, and a mark supplied through `pytest.param`
attaches to that instance rather than to the function:

```python
@pytest.mark.parametrize(
    "text, expected",
    [
        ("12", 12),
        ("-3", -3),
        pytest.param(
            "12.5",
            12,
            marks=pytest.mark.xfail(reason="truncation is a known defect"),
        ),
    ],
)
def test_parses_whole_quantity(text, expected):
    assert parse_quantity(text) == expected
```

The marked instance reports xfailed while the other instances pass, so one case's known defect
does not change the status of its neighbors. That is a statement about the instance's evidence,
not a passing contract: an expected failure records a defect, and the assertion still states what
the behavior should be. Use the instance-level mark when one input is known to fail, and use a
function-level mark when the whole case shares the condition. Collection rules for parametrized
instances, including how many items the run reports, belong to
[Collection, Isolation, And Coverage](collection-isolation-and-coverage.md#parametrized-cases-are-separate-collected-items).

## Evidence And Handoff

A passing pytest 9.2.0 run establishes only that the collected items' assertions held under that
command, configuration, and interpreter. Report the design evidence beside it: which expected
values came from the contract, which boundary each double replaced and which real boundary was
checked instead, and which assertions compare a promised result rather than merely reaching the
line. Where a case was not executed or a check was not run, report that state rather than
inferring success from the rest of the suite.

If a contract-consistent test exposes a production defect, preserve the assertion and the
observed mismatch, stop edits that depend on repairing production behavior, and hand the
production change to the writer behavior owner's `Five Caller-Observable Surfaces` section with the
contract, the reproduction, and the failing test. Test-only ownership does not authorize
the production edit, and weakening the assertion to restore green does not resolve the conflict.

## Failure And Diagnostic Inventory

- A test stays green across a change the contract should reject. The expectation came from the
  implementation's current output, so the test detects change rather than violation.
- A `pytest.raises(ValueError)` block passes and the intended call never runs. Setup inside the
  block raised first; the fixture belongs before the guard.
- An unexpected exception subclass satisfies a `pytest.raises(BaseError)` guard. The class-level
  match is subclass-tolerant and no exact-type assertion narrows it.
- A `match=` pattern passes on preconditions text. `re.search` matched an unanchored substring;
  anchor the pattern or assert a code or attribute instead.
- A double test passes while the installed system rejects the request. The double encoded a
  belief about the collaborator, and the framing or encoding was never observed.
- A double test passes while the receipt cannot be parsed downstream. The serialization boundary
  was replaced by the double and no real-boundary check covered it.
- A line is fully covered while a wrong result passes. The assertion accepts any value of the
  right shape, so execution and detection differ.
- A test passes in the suite while the call is type-incorrect. The run executed the test and no
  checker examined it.
- A parametrized case fails only in its second instance. The instances share one mutable parameter
  object, so the first instance changed the second instance's input.
- A single expected-failure mark changes the status of every instance. A function-level mark was
  used where only one input is known to fail.
- An `assert` in an imported helper fails with no expanded expression. The helper module was not
  collected as a test module, so pytest did not rewrite it.

## Limits And Evidence

This page reports documented mechanism from the pytest 9.2.0 release documentation and the
CPython 3.11+ reference; nothing was executed for it, and every example above is illustrative.

The pytest statements hold for the 9.2.0 release documentation linked at each claim. A rolling
`latest` page names no release, so the pin, not the page label, is the qualification; `pytest.raises`
matching, `match` search semantics, `monkeypatch` undo behavior, `tmp_path` lifetime, and
per-instance marks are version-specific runner behaviors, and a project's resolved version may
differ. Another framework has equivalent forms, and none of pytest's matching semantics are
transferred to it.

This page states design consequences only; the mechanism behind each routed question is stated on
its owner page.

The check-scope questions are outside this page: what a green result leaves unchecked is stated at
the reference quality page. No claim here sets a mock prohibition, a fidelity ratio, an assertion
count, a coverage target, or a defect-detection estimate, and no assertion-strength statement is
measured by a coverage percentage. Coverage counts execution of measured items, and a covered line
says nothing about whether an assertion would catch a wrong value.

## Ownership And Routing

This page owns oracle provenance, the rejection-assertion forms and error-identity ladder, what a
double proves and the boundary record it owes, assertion strength, the executed-versus-checked
distinction for test cases, and the design consequence of parametrized identity. It states no
procedure and authorizes no edit.

- Collection, import mode, fixture lifetime, effective configuration, coverage invocation,
  assertion rewriting, and the coverage-drop diagnosis are the question of
  [Collection, Isolation, And Coverage](collection-isolation-and-coverage.md).
- What a passing run and a coverage number establish, and how the recording model counts, are
  stated at
  `python-project-reference -> reference/test-evidence-and-coverage.md#the-three-claims-a-test-run-supports`.
- What a green type check covers, including unannotated bodies, `Any`, unresolved imports, and
  suppression scope, is stated at
  `python-project-reference -> reference/quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program`.
- What the `py.typed` marker obliges a distributing package to ship is stated at
  `python-project-reference -> reference/quality-scope-and-check-effects.md#the-pytyped-obligation`.
- Per-construct annotation runtime gaps are stated at
  `python-source-style-guide -> reference/annotations-and-typing-idioms.md#per-construct-gaps`.
- Module-cache behavior is stated at
  `python-project-reference -> reference/runtime-and-importability.md#__init__py-execution-and-the-module-cache`.
- A production change and its coupled caller-observable contract belong to
  `python-project-writer -> reference/behavior-and-caller-contracts.md#five-caller-observable-surfaces`.
- Tests for this repository's `scripts/python/` utilities belong to the
  `skill-script-python-test-writer` role, whose conventions are not project defaults.

These routes are reading pointers. Each grants no operation, tool, edit, permission, sequence,
approval, or completion authority.
