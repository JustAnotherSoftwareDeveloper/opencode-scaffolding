# Async Tasks And Cancellation

This page answers one question: when a coroutine, a task, an executor submission, or a
process-pool call is started, which part of it actually runs, what a cancellation stops,
and when shutdown waits for the work. It states the CPython asyncio and
concurrent-futures mechanics behind those three observations for Python 3.11 and later.
It refuses the adjacent caller-observation question of whether a particular coroutine
failure reaches its caller through `await`, a returned value, or a dropped task; that
question belongs to the source style guide. It also refuses the caller-contract question
of what a production change must preserve at its public boundary, which belongs to the
writer workspace.

Every statement here reports documented CPython mechanism from the asyncio task,
exception, event-loop, and developer pages and the concurrent-futures and multiprocessing
references as rendered for 3.15.2, with 3.11.18 branch differences called out where they
change the answer; no loop, task, executor, or process was run for this page. The page
selects no concurrency design, worker model, pool size, queue capacity, timeout, or
shutdown sequence; it recommends no async library or framework; and it reports no workload
measurement.

The mechanics answer in this order for the 3.11+ asyncio scope:

1. One event loop runs in one thread, and tasks cooperate only where they await.
2. Calling an `async def` function creates a coroutine; its body runs only when the
   coroutine is awaited or scheduled as a task.
3. A `TaskGroup` bounds a set of child tasks, cancels unfinished siblings after a
   failure, and aggregates failures, with `cancel()` arriving only in 3.15.
4. `gather` propagates the first failure without cancelling its siblings.
5. A bare task is held only weakly, and a never-retrieved exception is reported at
   collection rather than at the failure.
6. Cancellation is delivered at an await, raises a `BaseException` subclass, and is
   suppressed only with `uncancel()`.
7. Executors and process pools cross a thread or process boundary, and shutdown waits
   for running work that cancellation does not stop.
8. Blocking calls, including blocking log handlers, stall every task on the loop thread.

## One Loop Thread And Cooperative Scheduling

The CPython asyncio developer guide, as rendered for 3.15.2, states the model that decides
parallelism questions: an event loop runs in a thread and executes all callbacks and tasks
in that thread, and while one task is running no other task in the same thread runs. An
`await` suspends the running task and lets the loop run the next ready task
([asyncio developer guide](https://docs.python.org/3.15/library/asyncio-dev.html#concurrency-and-multithreading)).
Scheduling is therefore cooperative, not preemptive: a task keeps the loop thread until it
awaits, returns, or raises.

That rule gives `async def` a narrower meaning than it often appears to carry. The keyword
changes the function's interface and lets its body suspend at `await`; it does not move the
body to another thread or make a synchronous call inside it non-blocking. A long CPU
calculation, a blocking file read, a blocking network call, or a synchronous lock wait
inside a coroutine prevents every other task and I/O callback on the same loop from
progressing until it returns. The developer guide's remedy is `loop.run_in_executor()` for
blocking code, which moves the call to a separate execution context rather than making the
loop preemptive.

Thread affinity is part of the same rule. The guide states that almost all asyncio objects
are not thread-safe, so a worker thread must use `loop.call_soon_threadsafe()` for callbacks
or `asyncio.run_coroutine_threadsafe()` for coroutines; calling an async queue or lock
directly from another thread is outside its contract. To handle signals, the event loop must
run in the main thread. The guide also states that there is currently no way to schedule
coroutines or callbacks directly from a different process, so a process boundary needs its
own transport rather than a loop call ([asyncio developer guide](https://docs.python.org/3.15/library/asyncio-dev.html#concurrency-and-multithreading);
[event loop](https://docs.python.org/3.15/library/asyncio-eventloop.html)).

Mode bound: `run_in_executor()` may use a thread, interpreter, or process pool, so "move
blocking work off the loop" does not choose the execution context. This page states the
loop-affinity limit and leaves the pool choice, size, and policy to the caller. The claims
above describe the documented 3.15.2 guide; the guide states a thread-affinity model rather
than a per-platform event-loop policy.

## Coroutine Creation Versus Scheduling

Calling an `async def` function returns a coroutine object. The call does not run the body,
so nothing inside the function has happened yet, including any resource acquisition that
the body would perform. The body runs when the coroutine is awaited in the current flow or
scheduled as a task on a running loop with `asyncio.create_task()` or
`TaskGroup.create_task()` ([asyncio tasks](https://docs.python.org/3.15/library/asyncio-task.html#coroutines)).
Python 3.11 and later document `create_task(coro, *, name=None, context=None)` and
`TaskGroup`; `create_task()` requires a running loop.

```python
import asyncio


async def load_record(key):
    return {"key": key}


async def caller():
    pending = load_record("a-17")          # Created; the body has not run.
    task = asyncio.create_task(pending)    # Scheduled on the running loop.
    return await task                      # The result is observed here.
```

Assumption: `load_record` is an `async def` function and `caller` runs on a loop. The first
assignment creates a coroutine object, the second schedules it, and the `await` waits for
its result. An illustrative variant that returns `pending` without awaiting or scheduling
it leaves the body unexecuted; the coroutine is then a discarded object, not a running
unit of work. The same distinction applies inside a task group: the group schedules the
coroutine, while creating the coroutine alone schedules nothing.

Mode bound: scheduling belongs to the running loop, not to the coroutine object. A
coroutine created in one thread and awaited or scheduled on a different loop is outside the
documented affinity model above, and `asyncio.run()` creates and closes its own loop rather
than adopting an existing one.

## TaskGroup As A Lifetime Bound And Failure Aggregator

In CPython 3.11 and later, `asyncio.TaskGroup` is the documented structured-concurrency
construct for a set of related child tasks. It is an asynchronous context manager: tasks
created through the group are awaited when the context exits, whether the body exits
normally or with an exception
([asyncio TaskGroup](https://docs.python.org/3.15/library/asyncio-task.html#task-groups);
[3.11 TaskGroup](https://docs.python.org/3.11/library/asyncio-task.html#task-groups)).
The lifetime rule and the failure rule are separate and both matter.

- A normal exit waits for every child task the group accepted.
- The first child failure that is not `CancelledError` cancels the remaining child tasks
  and the containing body.
- Non-cancellation failures are combined into an `ExceptionGroup` or
  `BaseExceptionGroup` raised from the context manager.
- `KeyboardInterrupt` and `SystemExit` are re-raised directly rather than grouped.
- An exception raised by the group body is treated like a child failure for this purpose.
- Cancellation counts are preserved in the aggregate.
- The group keeps strong references to its tasks and propagates their outcomes.

```python
import asyncio


async def fetch_pair(client, first_id, second_id):
    async with asyncio.TaskGroup() as group:
        first = group.create_task(client.fetch(first_id))
        second = group.create_task(client.fetch(second_id))
    return first.result(), second.result()
```

Assumption: Python 3.11+ and a client whose `fetch` method returns an awaitable. On a normal
exit both tasks have completed and `result()` returns their values. If one child raises,
the sibling is cancelled and awaited before the group raises the aggregate; an external
write that the sibling already performed is not rolled back.

The version boundary is material. `TaskGroup` is new in 3.11, but several behaviours were
added later. The 3.11.18 branch documents `create_task()`, the failure-cancels-the-group
rule, `ExceptionGroup` aggregation, and the `KeyboardInterrupt`/`SystemExit` case, and it
documents no `cancel()` method. `TaskGroup.cancel()` was added in 3.15 for a nonexceptional
early exit. The inactive-group `RuntimeError` from `create_task()` is 3.13+, the
`GeneratorExit` special case changed in 3.15, and the `eager_start` option is 3.14+
([3.11 TaskGroup](https://docs.python.org/3.11/library/asyncio-task.html#task-groups);
[3.15 TaskGroup](https://docs.python.org/3.15/library/asyncio-task.html#task-groups)).
Code that calls `group.cancel()` therefore does not run on 3.11; the method is part of the
3.15 branch and later. Code that relies on the inactive-group error or the `GeneratorExit`
case is relying on a later branch.

## gather Leaves Siblings Running

In CPython 3.11 and later, `asyncio.gather()` is a different aggregation contract. With
the default `return_exceptions=False`, the first raised exception is propagated to the awaiter
immediately, and the other awaitables in the sequence are not cancelled and continue to run.
With `return_exceptions=True`, the call aggregates results and exceptions instead of
raising the first failure. Cancelling the `gather` call cancels its submitted awaitables
while the call is still pending; a cancelled member is treated as raising
`CancelledError` without cancelling the whole `gather`. The 3.11 branch adds a timing
bound: if `return_exceptions` is false, cancelling `gather` after it has been marked done,
for example after catching a propagated exception, cancels no submitted awaitable
([asyncio gather](https://docs.python.org/3.15/library/asyncio-task.html#asyncio.gather);
[3.11 gather](https://docs.python.org/3.11/library/asyncio-task.html#asyncio.gather)).

```python
results = await asyncio.gather(first(), second())
# If first() raises, this await raises while second() may still be running.
```

The observable difference from a task group is therefore not just the exception type. A
`TaskGroup` exit is a lifetime boundary: unfinished siblings are cancelled and awaited
before the group returns or raises. A default `gather` return is a result boundary: the
awaiter has the first failure, while sibling work may still be executing and may still
produce its own effects.

## Bare Tasks And The Never-Retrieved Outcome

In the 3.11+ asyncio task documentation, the event loop keeps only weak references to tasks
created with `asyncio.create_task()`. A task that is not referenced elsewhere may therefore
be garbage-collected at any time, even
before it finishes. `TaskGroup` is the documented alternative because it keeps strong
references, awaits its tasks, and propagates their outcomes. A fire-and-forget task whose
failure is never retrieved produces a "Task exception was never retrieved" report at
garbage collection rather than at the moment of failure. The `eager_start` option added in
3.14 changes when a task body begins; it does not remove the reference requirement or the
unretrieved-outcome behaviour ([asyncio create_task](https://docs.python.org/3.15/library/asyncio-task.html#asyncio.create_task)).

```python
asyncio.create_task(background())  # No reference retained; only a weak reference exists.
```

The consequence is that a retained reference and an observed outcome are two separate
obligations. Retaining a task in a set keeps it alive, but a done callback that only
removes it from that set does not retrieve its exception. The two documented outcomes are
to await the task or to retrieve and report its exception through an owner; the loop itself
does not supply either.

## Cancellation At An Await

In the 3.11+ asyncio task documentation, `Task.cancel()` requests cancellation. The same
documentation states that
`asyncio.CancelledError` is raised in the task at the next opportunity, which is the next
`await` point at which the task runs. Cleanup can run in `finally`, and a cancellation that
is caught should generally be propagated. The same page warns that structured-concurrency
components might misbehave if a coroutine swallows `CancelledError`, and it states that
suppressing the exception requires `uncancel()`
([task cancellation](https://docs.python.org/3.15/library/asyncio-task.html#task-cancellation);
[asyncio exceptions](https://docs.python.org/3.15/library/asyncio-exceptions.html#asyncio.CancelledError)).

`asyncio.CancelledError` directly subclasses `BaseException`, and that changed in 3.8 from
`Exception`. An `except Exception` clause therefore does not catch a cancellation. The
`uncancel()` and `cancelling()` methods are new in 3.11, which is the first branch on which
the documented suppression rule is expressible through that API.

```python
import asyncio


async def guarded(work, release):
    try:
        await work()
    except asyncio.CancelledError:
        raise
    finally:
        release()
```

Delivery is cooperative in a second sense: "at the next opportunity" is not "immediately".
A task that is computing without awaiting does not receive the cancellation until it
reaches an await, and no inspected source promises how much cleanup completes before the
exception arrives. The block above shows the intended shape: cleanup in `finally`, then
propagation. A handler that catches `CancelledError` and does not call `uncancel()` has
suppressed the request rather than completed it.

## Executors, Processes, And Shutdown

`loop.run_in_executor()` submits a synchronous callable to an executor and returns an
awaitable future. CPython 3.11+ also provides `asyncio.to_thread()`, which runs a callable
in the default executor; the function has been available since 3.9. A worker failure is
observable at the future's result boundary: `future.result()` re-raises the exception,
while joining the raw thread does not. An executor context normally waits for submitted
work at exit. `shutdown(wait=False)` does not make Python exit while executor work remains,
and `cancel_futures=True` cancels pending futures only, not calls that are already running.
`asyncio.run()` shuts down its default executor, so stopping a coroutine can still leave
process exit waiting on blocking worker code
([event loop](https://docs.python.org/3.15/library/asyncio-eventloop.html#asyncio.loop.run_in_executor);
[concurrent futures](https://docs.python.org/3.15/library/concurrent.futures.html);
[asyncio run](https://docs.python.org/3.15/library/asyncio-runner.html#asyncio.run)).

Process pools add a different boundary. Submitted callables, arguments, and results must be
picklable, and workers need an importable `__main__`. A library should accept a
caller-supplied multiprocessing context rather than silently choosing a start method,
because context-specific locks and queues may not interoperate. Forced termination can skip
`finally` blocks and exit handlers, corrupt inter-process queues, or strand locks; it is not
graceful task cancellation. Python 3.14 changed the default start methods away from `fork`,
so the actual interpreter and platform determine inherited state. Python 3.14 also adds
`InterpreterPoolExecutor`, which uses a separate interpreter per worker rather than an
ordinary shared-object thread pool ([multiprocessing](https://docs.python.org/3.15/library/multiprocessing.html#contexts-and-start-methods);
[concurrent futures](https://docs.python.org/3.15/library/concurrent.futures.html#concurrent.futures.InterpreterPoolExecutor)).

Mode bound: the executor type determines whether workers share memory, require pickling, or
carry interpreter state. This page states the shutdown and termination limits, not a pool
choice; a caller that needs a bounded shutdown has to supply cooperative stopping or a
different isolation design, because an async timeout around the await does not terminate a
running worker.

## Blocking Work And Blocking Logging

In CPython 3.11+ asyncio, blocking work inside a coroutine blocks the loop for the same
reason a CPU loop does: the loop thread is occupied, so no other task or callback runs.
Moving the call to
`run_in_executor()` or `to_thread()` removes it from the loop thread, but cancellation of
the awaiting coroutine does not stop a callable that is already executing in the worker.
The future can be cancelled while pending; a running call continues until it returns.

Logging is a second blocking surface. The asyncio developer guide's "Network logging can
block the event loop" note recommends a separate thread for handling logs or non-blocking
I/O, citing handlers that block
([network logging](https://docs.python.org/3.15/library/asyncio-dev.html#network-logging-can-block-the-event-loop)).
The statement is a one-sentence recommendation in a limitations page, not an analysis of
handler behaviour: it establishes that a logging handler can occupy the loop thread, not
which handlers do so under every configuration. A synchronous handler that waits on a
socket, a lock, or a slow device therefore shares the blocking-work limit above.

## Worked Case: Cancellation Returns While A Worker's Side Effect Continues

Consider a refresh coroutine that appends an audit record through a thread, and a caller
that cancels the coroutine after the task has had a chance to reach the executor call. The
example is illustrative; each step below names the observable it produces.

```python
import asyncio


def append_audit(path, record):
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(record + "\n")
        handle.flush()


async def refresh(path, record):
    await asyncio.to_thread(append_audit, path, record)


async def main():
    task = asyncio.create_task(refresh("audit.log", "refresh-start"))
    await asyncio.sleep(0)          # Give the task one scheduling turn.
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        print("caller saw cancellation")
```

In CPython 3.9+ asyncio, `asyncio.to_thread()` submits `append_audit` to the default
executor and the `await` is the point at which cancellation is delivered. When
`task.cancel()` runs, the task raises `CancelledError` at that await, and `main` handles it. The callable in the worker thread is
not interrupted: it can complete the write and flush after `main` has printed its message.
`asyncio.run()` and the executor context then wait for the default executor at shutdown, so
the process can remain alive after the cancellation was observed.

The case separates three facts that are easy to merge. The cancellation request succeeded
at the await; the worker's side effect was not cancelled; and shutdown is a third boundary
that waits for running work. The audit line may be present even though the caller saw a
cancellation, which is why a cancelled await is not evidence that an external effect was
rolled back. The case does not establish the reverse: if cancellation arrives before the
executor call starts, the callable may never run. Nor does it bound how long the worker or
the shutdown will take. A process-pool variant that is forcibly terminated is a different
case again, and forced termination can skip cleanup rather than complete it.

## Diagnostic Inventory

Use the observable first, then the mechanism that explains it. The version bound in each
item decides whether the mechanism can apply to the running branch.

1. A coroutine body never runs and no task owns it: the call created a coroutine object but
   neither awaited nor scheduled it. Python 3.11+ `create_task()` or `TaskGroup.create_task()`
   is the scheduling step.
2. `AttributeError` for `cancel` on a `TaskGroup`: the method was added in 3.15, and the
   3.11 branch documents no `cancel()`. An early stop has to be arranged through the group
   body or the child tasks on a branch without the method.
3. An `ExceptionGroup` is raised from a 3.11+ task-group exit after one child failed: the
   first non-cancellation failure cancelled unfinished siblings and was aggregated. A
   `KeyboardInterrupt` or `SystemExit` is re-raised directly instead.
4. A sibling is still running after `gather` raised on 3.11+ asyncio: default `gather`
   propagates the first failure without cancelling the other awaitables.
   `return_exceptions=True` changes the aggregation, not the sibling-cancellation rule.
5. "Task exception was never retrieved" appears at collection on 3.11+ asyncio: a bare task
   was weakly referenced and its outcome was never retrieved. The task group or an explicit
   owner that awaits or reports the exception is the documented alternative.
6. `CancelledError` passes through an `except Exception` handler: the exception directly
   subclasses `BaseException` since 3.8. Suppression requires `uncancel()` on 3.11+.
7. The caller has returned but the process does not exit under CPython 3.11+: a running
   executor call is still awaited at shutdown. `cancel_futures=True` affects pending
   futures only, and `shutdown(wait=False)` does not make Python exit while the work remains.
8. The loop stalls during a synchronous call or a network log handler under CPython 3.11+
   asyncio: all callbacks and tasks for that loop run in one thread. Blocking work belongs
   in an executor context, and blocking log handling is a separate thread or non-blocking
   I/O by the developer guide's recommendation.

## Limits And Evidence

- The page scope is CPython 3.11+ asyncio and concurrent-futures. The task, exception,
  event-loop, executor, and multiprocessing claims are bounded to the 3.15.2 renderings
  named above; the 3.11.18 branch is cited where its documentation differs.
- `TaskGroup` claims carry four separate bounds: initial semantics in 3.11, the
  inactive-group `RuntimeError` in 3.13, `eager_start` in 3.14, and `cancel()` plus the
  `GeneratorExit` case in 3.15. A statement about one bound does not transfer to another.
- `gather` cancellation is bounded by call state. The statement that cancelling `gather`
  cancels its submitted awaitables holds only while the call is still pending; after the
  call is marked done, the 3.11 branch documents that no submitted awaitable is cancelled.
- Cancellation is delivered at the next opportunity, not immediately, and no inspected
  source bounds how much cleanup completes before delivery. The propagation default is
  strong rather than absolute because the documentation permits suppression with
  `uncancel()`.
- Weak references explain possible collection before completion; the documentation does
  not quantify when collection occurs or promise that a particular task survives without a
  strong reference.
- Executor shutdown waits for running calls but states no completion time. Forced process
  termination is not graceful cancellation, and the 3.14 default start-method change means
  inherited state depends on the actual interpreter and platform.
- The logging statement is a one-sentence recommendation in a limitations page. It does not
  classify handlers, measure blocking, or establish that every handler blocks.
- No platform-specific event-loop policy, scheduling order, cleanup duration, or transfer
  of an effect between layers is asserted here. The page selects no concurrency design,
  worker model, pool size, queue capacity, timeout, or shutdown sequence, and no workload or
  target runtime was supplied.

## Ownership And Routing

This page owns loop affinity, coroutine scheduling, task lifetime, task-group and `gather`
aggregation, cancellation delivery and suppression, task references, and executor and
process shutdown limits. It does not own the caller-observation question: whether a
coroutine failure reaches its caller through `await`, a returned value, or a dropped task,
and what a caught exception type establishes about the traceback, belong to
`python-source-style-guide -> reference/async-and-error-boundaries.md#await-delivers-the-failure`.
It does not own the caller-observable contract of a production change, including timing,
deadline, retry, and exception-translation surfaces, which belongs to
`python-project-writer -> reference/behavior-and-caller-contracts.md#five-caller-observable-surfaces`.
A production change that alters task ownership, cancellation behavior, or shutdown
belongs to
`python-project-writer -> reference/change-design-and-validation.md#keep-failure-and-timing-behavior-observable`.

Two neighbouring mechanics stay with their owners. Whether a public API promises an
exception type, and how a deprecation is signalled, belongs to [API Contracts And
Deprecation](api-contracts-and-deprecation.md); this page states the task-group
and cancellation surfaces without turning them into an API promise. Handler selection,
record content, and logging configuration belong to [Logging And
Records](logging-and-records.md); this page states only the loop-blocking
consequence of a synchronous handler.

Each route names one owner and grants no operation, tool, edit, permission, sequence,
approval, or completion authority. No route here passes through a second answer page.
