# Async And Error Boundaries

This page answers one question: when a coroutine raises, what does its caller observe
— an exception delivered at the `await`, an ordinary return value, or nothing because
the task was dropped? It refuses the adjacent runtime-mechanics question of how the
loop schedules a task, when that task is collected, how cancellation is delivered, how
`TaskGroup` or `gather` aggregates failures, and when shutdown waits for work; that
question belongs to
`python-project-reference -> reference/async-tasks-and-cancellation.md#async-tasks-and-cancellation`.
The two page names are close, but the questions are not: this page reads the caller's
side of the boundary, and the reference page reads the runtime that produces it.

Every statement here reports documented CPython 3.11+ language and `asyncio` behavior,
with the CPython documentation rendered as 3.15.2 and 3.11 branch differences named
where they change the answer; no coroutine, task, loop, or exception boundary was
executed for this page, so every example is illustrative. The page selects no async
framework, concurrency design, timeout, retry, queue capacity, or exception-handling
policy, and no formatter, linter, or type-checker configuration.

Read the caller-observation shapes in this order:

1. An awaited coroutine delivers its exception at the `await` expression.
2. A coroutine that returns completes the caller's `await` with a value.
3. A task dropped without an awaiter has no caller to raise in.
4. A caught exception type records a handler match, not the traceback's origin.
5. A retained task reference is not a retrieved outcome.

## Await Delivers The Failure

In CPython 3.11+, an exception raised inside an awaited coroutine propagates out of the
`await` expression in the awaiting coroutine. The awaiting frame is the caller for this
purpose: its `try`/`except` can handle the exception, or the exception can continue
outward to the next frame. The observation point is the `await`, not the function call
that produced the awaitable. The tutorial states the underlying rule that a handler
receives an exception raised inside a function called from its `try` clause, even
indirectly ([Python tutorial: Handling Exceptions](https://docs.python.org/3.15/tutorial/errors.html#handling-exceptions)).

```python
async def read_count(store, key):
    value = await store.get(key)
    if value is None:
        raise LookupError(key)
    return int(value)


async def caller(store):
    try:
        return await read_count(store, "a-17")
    except LookupError as exc:
        print("caller observed", type(exc).__name__)
        raise
```

Illustrative. When `store.get` returns `None`, `read_count` raises
`LookupError`. The `await` in `caller` raises into the `except` clause, which prints
`caller observed LookupError`. The bare `raise` then hands the same failure to
`caller`'s awaiter. A caller that does not catch it receives it at its own `await` in
the same way. Assumption: `store.get` is awaitable and `read_count` is a coroutine
function.

The bound is the reveal point. The failure is observed when the awaitable is awaited,
not at the call that produced it. An awaitable that no frame awaits has no `await` at
which to deliver the failure.

## Return Completes Without A Failure Channel

In CPython 3.11+, an `await` that completes normally yields the awaited coroutine's
return value. When a coroutine handles its own failure and returns, the caller receives
that value through the same channel as a successful result. No exception is delivered,
so a `try`/`except` around the caller's `await` does not run. This is the return shape:
completion, not failure, is what the caller observes.

```python
async def read_count_or_none(store, key):
    try:
        return await read_count(store, key)
    except LookupError:
        return None


async def caller(store):
    count = await read_count_or_none(store, "a-17")
    print(count is None)
```

Illustrative. `read_count` is the coroutine defined in the first shape. An invalid key
produces `None`; the `await` in `caller` completes, `caller` prints `True`, and no
`except` in `caller` runs. The failure existed inside `read_count_or_none`, but the
caller sees only the returned value. Because `None` can also be a plausible successful
value, the caller cannot distinguish a recovered failure from a valid absence through
the exception channel; that distinction has to be encoded in the value or reported by
the callee.

Python does not await a returned coroutine automatically. When `work` is a coroutine
function, `return await work()` completes with `work`'s result or delivers `work`'s
exception, while `return work()` completes with the coroutine object itself. The
caller then holds an unexecuted awaitable, and the inner failure is observed only if
some frame awaits that object. For CPython 3.11+, this is a property of the return
expression, not of the caller's `try` block.

A return can also replace an exception that is already in flight. The tutorial states
that a `return` in a `finally` clause during an active exception completes the call
with the returned value and does not re-raise the exception, and that CPython 3.14
emits a `SyntaxWarning` for that form
([Python tutorial: Defining Clean-up Actions](https://docs.python.org/3.15/tutorial/errors.html#defining-clean-up-actions)).
The suppression is older; the warning is the 3.14 addition. The caller sees a normal
completion and has no exception to inspect.

## A Dropped Task Has No Caller

A task created with `asyncio.create_task()` is a handle, not an observation. The call
returns a `Task` object; if the calling coroutine drops that object and no other frame
awaits or retrieves it, no frame receives the failure. In CPython 3.11+ `asyncio`, the
event loop holds only a weak reference to such a task, so a task retained nowhere else
may be collected before it finishes. A task that finishes with an exception nobody
retrieves produces the message `Task exception was never retrieved` when it is
collected. That message is a report about a task, not an exception raised
in the caller. Task references, collection timing, and the report's mechanism are
stated in
`python-project-reference -> reference/async-tasks-and-cancellation.md#bare-tasks-and-the-never-retrieved-outcome`.

```python
import asyncio


async def start_refresh(store):
    asyncio.create_task(read_count(store, "a-17"))
    return "scheduled"


async def caller(store):
    status = await start_refresh(store)
    print(status)
```

Illustrative. `read_count` is the coroutine defined in the first shape. `caller` prints
`scheduled`. If the detached task runs and `read_count` raises, the caller has already
completed and no `except` in `caller` sees the failure. The discarded task object is
the reason: waiting for the task would turn the failure into an exception at that
`await`, and retrieving its outcome later would at least report it. Retaining the task in a set keeps it from being collected, but it
does not retrieve the outcome; a done callback that only removes the task from the set
leaves the exception unobserved.

The weak hold explains the silence; the unretrieved report is its late diagnostic.
Both belong to the runtime page, not to this one. This page owns only what the caller
sees, which is nothing.

## A Caught Type Is Not A Traceback

In CPython 3.11+, an `except SomeError as exc` clause establishes that the protected
region propagated an exception the clause matched, and that `exc` names the exception
instance. It does not establish that the exception is an instance of the named class
alone. The tutorial states that an `except` clause matches instances of the named
class and its subclasses, and that the clause variable binds the actual instance
([Python tutorial: Handling Exceptions](https://docs.python.org/3.15/tutorial/errors.html#handling-exceptions)).
A `LookupError` clause therefore catches a `KeyError`, and `type(exc)` is `KeyError`,
not `LookupError`. A handler that records the clause's name records its own filter, not
the failure's identity.

```python
try:
    raise KeyError("a-17")
except LookupError as exc:
    print(type(exc).__name__)
```

Illustrative. This prints `KeyError`. The clause matched because
`KeyError` is a subclass of `LookupError`; the instance, not the clause, carries the
concrete type and the traceback.

A traceback is normally created when an exception is raised and attached to it as
`__traceback__`; `with_traceback()` can set a different one. The language reference
states both, together with the chaining rules
([raise statement](https://docs.python.org/3.15/reference/simple_stmts.html#the-raise-statement)).
The traceback records the frames the exception propagated through, but a caught type
does not establish where in that stack the exception originated. A wrapper that
catches `ValueError` and raises `RuntimeError` from it gives the caller a
`RuntimeError` whose newest frame is the wrapper's `raise`; the original `ValueError`
is reachable through `__cause__`, not through the `RuntimeError` traceback alone. A new
exception
raised while another is being handled attaches the earlier one as `__context__`, and
`raise ... from None` suppresses the context display. The traceback and the causal
link are separate records.

In CPython 3.11+, modifying the traceback of the active exception in an `except` clause
also changes what a later bare `raise` re-raises; the language reference records that
change from 3.11. A caught type therefore does not establish traceback integrity
either: `with_traceback()` can replace the traceback, and a handler can modify it
before re-raising.

What the clause does establish is local to the handler: an exception compatible with
the named type reached this point and is available as an instance. It does not
establish where the exception was raised, what caused it, whether its traceback is the
original one, or what the handler's caller will observe. The handler can return a value
(the return shape), re-raise the same exception (the await shape), or raise a new one
with a cause. The caller's observation is decided by that next step, not by the type in
the `except` clause.

## What Fails

- An `await` returns a value for input the caller knows is invalid: the callee caught
  the failure and returned. The caller has no exception to inspect, and a sentinel such
  as `None` may also be a valid result.
- An async function uses `return work()` instead of `return await work()` for a
  coroutine function: the caller receives an unexecuted awaitable, and the inner
  failure is not delivered by that return.
- No exception appears at `asyncio.create_task(...)`, and no caller sees the work's
  outcome: the task object was discarded, so no caller awaited it. The failure may
  appear only as the unretrieved-task report.
- `Task exception was never retrieved` appears at collection: a task finished with an
  exception that was never awaited or retrieved. The report is not a caller exception,
  and its timing is collection, not failure.
- An `except` clause logs `LookupError` while the actual exception was `KeyError`: the
  clause matched a subclass, and `type(exc)` is the record of the concrete class.
- A traceback's newest frame is a wrapper's `raise` line rather than the original
  failure: the wrapper raised a new exception, and `__cause__` or `__context__` carries
  the earlier one. The traceback alone does not prove the causal order.
- A printed traceback no longer matches the raise site: `with_traceback()` or the 3.11
  traceback-modification rule replaced or extended it. A caught type does not establish
  traceback integrity.
- A `return` in a `finally` block during an active exception produces a normal return
  and no caller-visible exception; CPython 3.14 emits a `SyntaxWarning` for that form.

## Limits And Evidence

- The language claims hold for CPython 3.11+. The exception-matching, chaining, and
  traceback statements were read in the 3.15.2 tutorial and language reference, and the
  3.11 traceback-modification change is named where it decides the answer. A language
  construct introduced after 3.11 is not documented here as available on 3.11.
- Await propagation is a language-level consequence of awaiting a coroutine. The
  dropped-task consequence is specific to `asyncio` task objects; another async
  framework has its own task object and its own report, and this page selects none.
- The weak-reference consequence is bounded to possible collection before completion.
  The documentation does not quantify when collection occurs or promise that a task
  without a strong reference survives. The unretrieved report is emitted at collection,
  not at the failure.
- A caught type establishes handler compatibility only. It does not establish the
  concrete class, the origin of the exception, traceback integrity, the causal chain,
  or what the handler's caller will observe.
- A cancelled await may already have produced its effect; an exception observed at an
  await is not a rollback. Task lifetime and cancellation mechanics are stated in
  `python-project-reference -> reference/async-tasks-and-cancellation.md#cancellation-at-an-await`.
- This page selects no async framework, concurrency design, worker model, pool size,
  timeout, retry, queue capacity, or shutdown sequence, and no formatter, linter, or
  type-checker configuration. It reports no workload or reader measurement.

## Ownership And Routing

This page owns the caller-observation boundary: whether an awaited coroutine delivers
its exception, whether a return completes without one, why a dropped task reports
nothing to its caller, and what a caught exception type does and does not establish
about the traceback. It owns no runtime mechanic.

- Task lifetime and cancellation mechanics are stated in
  `python-project-reference -> reference/async-tasks-and-cancellation.md#async-tasks-and-cancellation`.
  That page owns the loop and cooperative scheduling, task lifetime and references,
  cancellation delivery and suppression, `TaskGroup` and `gather` aggregation, and
  executor and process shutdown.
- A production change that alters error handling, return shape, or a caller-visible
  failure is owned by
  `python-project-writer -> reference/behavior-and-caller-contracts.md#five-caller-observable-surfaces`.
- Failure-test design, including asserting that a specific exception type is raised, is
  owned by
  `python-project-test-writer -> reference/test-design-and-measurement.md#rejection-assertions-and-error-identity`.

A route is a reading pointer; it grants no operation, tool, edit, permission, sequence,
approval, or completion authority.
