# Functions, Classes, And State

This page answers how a Python callable binds its receiver, where a default or class
attribute persists, how deep a copy reaches, and what a decomposition or a pass-through
wrapper costs a caller. It refuses the adjacent question of an ideal function size or
class-per-file rule; it also refuses module placement, the public-API promise, and
formatter or checker configuration, each of which belongs to its named owner.

Read the mechanisms in this order, because each later question assumes the binding and
state facts above it:

1. Read what `def`, `@staticmethod`, and `@classmethod` bind.
2. Trace a default from the `def` statement to the calls that share it.
3. Decide whether an attribute is class-wide or per-instance.
4. Measure the depth a copy reaches.
5. Preserve order, side effects, and cleanup through a decomposition.
6. Price a wrapper that only forwards, then read the failure inventory.

## Bind A Receiver The Caller Can See

An attribute read on an instance consults the type's data descriptors first; a data
descriptor such as a property takes precedence over the instance dictionary. Otherwise the
instance dictionary wins, then the type's other attributes along its bases, and a non-data
descriptor is bound when found. When the type's entry is a descriptor, Python invokes its
`__get__` method instead of returning the stored object, and the descriptor performs the
binding ([Python 3.15.2 data model: Invoking
descriptors](https://docs.python.org/3/reference/datamodel.html#invoking-descriptors)). A
function stored in a class body is a non-data descriptor: `amount.as_float` invokes the
function's `__get__` with the instance, so the first positional argument is that instance.
`Amount.as_float` performs class binding, which passes `None` as the instance, so the call
returns the function without a receiver.

The three callable forms differ only in what the descriptor supplies:

- A `def` in a class body creates a method. An instance call binds the instance; a class
  call returns the plain function, so the instance must be passed explicitly.
- `@staticmethod` wraps the function in a `staticmethod` object, itself a non-data
  descriptor. Its `__get__` returns the underlying function without a receiver, so both
  the class and the instance call require every argument explicitly.
- `@classmethod` wraps the function in a `classmethod` object, also a non-data descriptor.
  Its `__get__` binds the class: the class itself on a class call, and `type(instance)` on
  an instance call. A subclass therefore receives the subclass as `cls`.

```python
class Amount:
    def __init__(self, cents: int = 0) -> None:
        self.cents = cents

    def as_float(self) -> float:
        return self.cents / 100

    @classmethod
    def from_cents(cls, cents: int) -> "Amount":
        return cls(cents=cents)

    @staticmethod
    def is_negative(cents: int) -> bool:
        return cents < 0
```

Illustrative; not executed. With `amount = Amount(250)`, the calls behave as follows:

- `amount.as_float()` supplies `amount` as `self` and returns `2.5`.
- `Amount.as_float(amount)` supplies `amount` explicitly and returns the same value.
- `Amount.from_cents(250)` and `amount.from_cents(250)` both supply `Amount` as `cls`.
- `Amount.is_negative(-1)` and `amount.is_negative(-1)` supply only `-1`; no receiver is
  added.

`self` and `cls` are PEP 8 naming conventions, not keywords. Binding supplies the first
positional argument under whatever name the definition uses, so a method whose first
parameter is `this` still receives the instance; the conventional names let a reader
recognize the receiver without reading the body ([PEP 8: Function And Method
Arguments](https://peps.python.org/pep-0008/#function-and-method-arguments)). A parameter
named `cls` on a plain `def` receives the instance, not the class, because the decorator,
not the name, selects class binding.

The non-data part has a visible consequence. An instance attribute of the same name
shadows the method, so after `amount.as_float = 1`, `amount.as_float()` raises
`TypeError` and `Amount.as_float` is unchanged. A `property` is a data descriptor instead,
so an instance cannot override it, and assigning to a property without a setter raises
`AttributeError` ([Python 3.15.2 data model: Implementing
descriptors](https://docs.python.org/3/reference/datamodel.html#implementing-descriptors)).

These statements hold for Python 3.11+ under the default attribute lookup path. A class
that defines `__getattribute__` or `__getattr__` changes that path; its fallback order is
outside this page.

## Evaluate A Default Once Per Definition

Default parameter values are evaluated from left to right when the `def` statement
executes, not on each call ([Python 3.15.2 function
definitions](https://docs.python.org/3/reference/compound_stmts.html#function-definitions)).
The resulting object is stored with the function and reused whenever a call omits that
argument. An immutable default such as `0` or `None` is harmless because no call can
mutate it in place. A mutable default such as `[]` is one object shared by every omitting
call, which is a documented source of surprising state ([Google Python Style Guide:
Default Argument
Values](https://google.github.io/styleguide/pyguide.html#s2.12-default-argument-values)).

```python
def append_event(event, events=[]):
    events.append(event)
    return events


first = append_event("created")
second = append_event("sent")
```

Illustrative; not executed. The list was created once when the `def` statement ran. After
the two calls, `first is second` is `True`, and both names show `['created', 'sent']`; the
second call appended to the same list the first call returned.

Use per-call initialization when omission means "make a new list":

```python
def append_event(event, events=None):
    if events is None:
        events = []
    events.append(event)
    return events
```

Now an omitted argument builds a fresh list, while an explicitly supplied list is still
mutated. The `None` sentinel is appropriate only when `None` is not itself a meaningful
argument value; if it is, use a private sentinel or a different signature rather than
collapsing two meanings.

The evaluation rule holds for Python 3.11+ and does not depend on the call count or on the
caller. The `None` pattern is a convention built on that rule, not a language special
case.

## Share Or Initialize State Deliberately

A class attribute is created when the class body executes; instances of that class object
look it up unless they have their own entry of the same name. Assignment through
`self.name = value` writes the instance dictionary unless a data descriptor on the type
intercepts the set. A mutation such as
`self.counts[key] = value` does not assign the name; it reads the object found by lookup
and mutates that object, so a mutable class attribute remains shared.

```python
class RequestCounter:
    counts = {}

    def record(self, customer_id):
        self.counts[customer_id] = self.counts.get(customer_id, 0) + 1
```

Illustrative; not executed. Two `RequestCounter` objects update one dictionary:
`first.counts is second.counts` is `True`, and neither instance gains a `counts` entry in
its own `__dict__` by calling `record`. This is correct only when the sharing is
intentional and the registry has a clear lifetime.

For per-instance counts, initialize the mapping on each object:

```python
class RequestCounter:
    def __init__(self):
        self.counts = {}

    def record(self, customer_id):
        self.counts[customer_id] = self.counts.get(customer_id, 0) + 1
```

Now `first.counts is second.counts` is `False`; each `__init__` call creates a new
dictionary, and the class defines no `counts` attribute at all. A later
`self.counts = {}` on one instance shadows a class attribute only for that instance; the
other instances still read the shared object.

Use class attributes for genuinely class-wide data such as immutable constants, or for
mutable shared registries only when the shared behavior is deliberate. State that should
belong to one object is initialized in `__init__`; a class attribute and an instance
attribute are not interchangeable spellings of that state ([Python 3.15.2 class
definitions](https://docs.python.org/3/reference/compound_stmts.html#class-definitions)).
This lookup model holds for Python 3.11+; a data descriptor on the class, such as a
property, intercepts assignment before the instance dictionary and is the exception
stated under binding above.

## Copy To The Depth The State Needs

Assignment binds a new name to the same object; it does not copy ([copy — Shallow and
deep copy operations](https://docs.python.org/3/library/copy.html)). For a mutable
container, `copy.copy` constructs a new outer object and inserts references to the objects
found in the original, so the outer identity changes while the elements do not.
`copy.deepcopy` recursively inserts copies and keeps a memo of objects already copied, so
a self-referential structure terminates. Deep copy is not universal: it does not copy
types such as modules, methods, stack traces, stack frames, files, sockets, and windows,
and it returns functions and classes unchanged, so a deep copy can still share those
objects. An object can define `__copy__` or `__deepcopy__` to change its own result.

```python
import copy

original = [[1, 2], [3]]
alias = original
shallow = copy.copy(original)
deep = copy.deepcopy(original)

original[0].append(99)
```

Illustrative; not executed. `alias is original` is `True`. `shallow is original` is
`False`, but `shallow[0] is original[0]` is `True`, so the append is visible through
`shallow`. `deep[0] is original[0]` is `False`, so `deep` still shows `[[1, 2], [3]]`
while `original` and `shallow` show `[[1, 2, 99], [3]]`.

Choose the shallow copy when the outer container is the state boundary and the elements
are immutable or deliberately shared. Choose the deep copy when nested mutation must not
cross the boundary, and record the excluded object types it still shares. These statements
hold for Python 3.11+ with the `copy` module as rendered in the 3.15.2 library reference;
a class's own copy hooks can replace either result.

## Decompose Without Moving The Contract

An all-in-one export function hides several responsibilities and their order:

```python
def export_customer(customer, destination):
    validate_customer(customer)
    query = make_sql(customer)
    write_audit_log(customer)
    payload = serialize_customer(query)
    write_payload(destination, payload)
    send_completion_email(customer)
```

One behavior-preserving decomposition isolates the serialization-and-write unit:

```python
def _write_export(query, destination):
    payload = serialize_customer(query)
    write_payload(destination, payload)


def export_customer(customer, destination):
    validate_customer(customer)
    query = make_sql(customer)
    write_audit_log(customer)
    _write_export(query, destination)
    send_completion_email(customer)
```

The orchestrator still shows the observable order: validate, build the query, audit,
serialize and write, then notify. The helper takes over one contiguous unit and keeps its
place in that order. Moving serialization before the audit, notifying before the write,
swallowing an error, or changing cleanup can change the contract even when every step
still runs.

Cleanup belongs to the frame that owns the resource:

```python
def import_rows(path):
    handle = open(path)
    try:
        rows = parse_rows(handle)
        return store_rows(rows)
    finally:
        handle.close()
```

Extracting `parse_rows` is safe because the owning frame still runs the `finally`. Moving
the `open` and `close` into a helper that returns parsed rows moves the close earlier;
moving only the `close` into a helper that receives an open handle leaves the close unrun
on a failure before the helper call. In both cases the exception path changes what the
caller observes.

Do not split blindly when ordering, transaction scope, or failure behavior is itself the
operation's purpose. These statements hold for Python 3.11+ and describe observable order,
failure, and cleanup; they do not set a maximum function size.

### Price A Pass-Through Wrapper

A wrapper that only forwards adds cost without adding a contract:

```python
def get_customer(customer_id):
    return _get_customer(customer_id)


def _get_customer(customer_id):
    return repository.get(customer_id)
```

The call still reaches the repository, but every invocation performs one more call and
return, and an unhandled exception's traceback carries an additional frame for
`get_customer`. The wrapper explains no validation, translation, isolation, or stable
boundary, and a reader may assume it does. Keep the split only for a real public/private
boundary, an adapter, or an isolation seam; otherwise call the target directly. This holds
for Python 3.11+ and states a call-and-frame count, not a timing measurement.

## What Fails

Each entry names an observable outcome and the check that identifies it.

- **A default list grows across calls.** A mutable default is created once per `def`; a
  later omitted-argument call sees the earlier append. Check `first is second` or
  `id(first) == id(second)`.
- **Two instances share one class attribute.** Mutation through `self.name[...]` reaches
  the class object, so counts combine across instances. Check `first.__dict__` for a
  missing entry and `id(first.counts) == id(second.counts)`.
- **An instance assignment hides only that instance's view.** `self.counts = {}` creates
  an instance entry; other instances still read the class attribute. Compare both
  `__dict__` values.
- **A method is shadowed by data.** Because a function is a non-data descriptor,
  `obj.method = value` wins; `obj.method()` then raises `TypeError` because the attribute
  is no longer callable.
- **A static method receives no receiver.** Calling a `@staticmethod` that declares `self`
  with no instance raises `TypeError` for the missing argument; the decorator, not the
  parameter name, decides binding.
- **A class method receives the class, not the instance.** `obj.from_cents(...)` passes
  `type(obj)` as `cls`; instance fields are not bound to `cls`, and reading one through it
  fails unless the class exposes it.
- **A shallow copy still shares nested state.** `shallow is not original` can be true while
  `shallow[0] is original[0]`; mutating the nested object changes both.
- **A deep copy still shares excluded objects.** Modules, methods, stack traces, frames,
  files, sockets, and windows are not copied; functions and classes come back unchanged.
- **A decomposition changes the caller's observation.** Reordering audit and write,
  swallowing the write error, or moving the `finally` boundary changes order, failure, or
  cleanup.
- **A pass-through wrapper costs a frame.** The traceback names both functions, and the
  caller may read validation or translation into a wrapper that performs neither.

## Limits And Evidence

This page reports documented mechanism from the Python 3.11+ language reference, the
`copy` library documentation, PEP 8, and the named publisher guide, rendered as 3.15.2 and
inspected on 2026-11-16; no interpreter was run for it, so every code fragment is
illustrative.

- Attribute binding statements assume the default lookup path. A class that defines
  `__getattribute__` or `__getattr__` can change attribute lookup; an object that defines
  `__copy__` or `__deepcopy__` can change a copy result.
- The worked copy case assumes no copy hooks. The excluded types and the unchanged
  functions and classes bound what a deep copy can still share.
- Default statements assume the default expression is evaluated in the defining scope when
  the `def` executes; they do not describe closure rebinding or a later call's local
  scope.
- Decomposition and wrapper statements describe observable calls, frames, order, and
  cleanup. They are not performance measurements and do not establish a maintainability
  benefit.
- This page states no universal function size, argument count, or class-per-file rule,
  and it reports no reader-comprehension measurement.

## Ownership And Routing

This page owns callable binding for `def`, `@staticmethod`, and `@classmethod`; default
evaluation and persistence; class and instance attribute lookup; copy depth; and the
order, side-effect, and cleanup consequence of decomposition. It owns no module placement,
public-API promise, or formatter or checker configuration, and it authorizes no edit.

- The public-API promise and deprecation channels are stated in
  `python-project-reference -> reference/api-contracts-and-deprecation.md#api-contracts-and-deprecation`.
- Layout and import-resolution mechanics are stated in
  `python-project-reference -> reference/runtime-and-importability.md#runtime-and-importability`;
  this page does not decide package layout.
- Name roles and import forms belong to
  [Names And Imports](names-and-imports.md#names-imports-and-exports).
- This page states no formatter or checker configuration and selects no tool or rule.
- Annotation syntax in the examples is illustrative; what an annotation establishes
  belongs to
  [Annotations And Typing Idioms](annotations-and-typing-idioms.md#annotations-and-typing-idioms).

A route is a reading pointer; it grants no operation, tool, edit, permission, sequence,
approval, or completion authority.
