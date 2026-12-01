# Behavior And Caller Contracts

This page answers what a caller can observe when a production change lands: the value it receives, the state of objects it still holds, the channel a failure arrives through, the public name and type surface it programs against, when the effect happens, and what side effects survive the call. It refuses the adjacent question of which project facts bound a change and how far validation reaches, which belongs to [Change Design And Validation](change-design-and-validation.md); it also refuses the runtime mechanics of loop scheduling, task lifetime, and cancellation, which belong to the reference workspace, and the separate questions of test design and checker configuration.

Read the page in this order:

1. Five caller-observable surfaces, each with the mechanism that makes it observable and one divergence case.
2. The failure-channel set, including the routed console-script and cancellation mechanics.
3. The public runtime path and the type path as independent surfaces.
4. Timing, timeout, deadline, and retry as caller-observable behavior.
5. Side effects, cleanup, and defaults.
6. A worked consumer-mismatch case and its ordered read.
7. A separator between mechanism and convention.
8. Limits and ownership routes.

## Five Caller-Observable Surfaces

A surface is caller-observable when a caller can answer it differently after a change even though the change is small. Each surface below states the mechanism this page owns. Where the mechanism belongs to another page, the sentence states the consequence and routes.

### The Returned Value And The Mutated Argument

CPython 3.11+ binds a call's arguments to the caller's objects; it does not copy them at the boundary. A function can return a new object, mutate an object it received, or both. The caller observes the returned object and the state of any object it still holds, which are two different observations whenever the return value is not the same object as the argument. Identity and equality are also separate: a rewrite that returns an equal copy preserves `==` and breaks a caller that compares with `is`. This is language semantics, not a library feature, and no version gate applies inside the 3.11+ scope.

Divergence case: a function that filled a caller-supplied mapping in place is changed to build and return a new mapping. A test on the return value still passes because the contents are equal, while a caller that ignores the return and reads its own mapping now sees an empty object. The successful result did not change; the observable surface did.

```python
def apply_defaults(options, defaults):
    for key, value in defaults.items():
        options.setdefault(key, value)
    return options
```

Illustrative. The caller's `options` is mutated. A version that builds `merged = dict(defaults); merged.update(options); return merged` leaves the caller's object untouched while returning an equal mapping.

### The Failure Channel

A failure is caller-observable through the exception that propagates into the calling frame. The type, its base classes, its cause chain, its aggregation, and the boundary at which it is observed are all part of the channel, so a change of channel is visible even when the underlying condition and message are identical. CPython 3.11+ documents exception chaining: `raise NewError(...) from exc` records `exc` as `__cause__`, and `raise ... from None` suppresses the implicit context a caller would otherwise read ([Python tutorial: Exception chaining](https://docs.python.org/3.15/tutorial/errors.html#exception-chaining)).

Divergence case: a function that let `FileNotFoundError` escape now translates it to a project `ConfigMissing` error with the original as its cause. The file-absent condition, the message, and the successful return are unchanged, but a caller whose handler names `FileNotFoundError` no longer runs. A caller with `except Exception` still catches the new error, which is why a broad smoke test can pass while the channel changed.

```python
try:
    load(path)
except FileNotFoundError as exc:
    raise ConfigMissing(path) from exc
```

Illustrative. The caller of the translated function observes `ConfigMissing`; the original failure is readable through `__cause__`.

### The Public Runtime Path And The Type Path

The runtime path and the type path are independent. The runtime path is the import resolution and the names actually bound when the caller's code runs. The type path is what a static checker reads from the annotations and the typed interface a distribution advertises. A change can move one path while leaving the other unchanged, and the two records answer different questions even for the same function. The runtime mechanics hold for CPython 3.11+.

Divergence case: a library documents a parameter as `str | None` and its body still maps `None` to a default. A change narrows the annotation to `str` without touching the body. The runtime call with `None` still succeeds and returns the same value, while a checked client that passes `str | None` now fails at the call. The interpreter accepted a value the annotation excludes; the checker rejected a call the interpreter serves.

Two consequences of the runtime and type paths are caller-observable. A change to the exported public names is caller-visible even when the module still defines them; the public-API promise and deprecation channels are stated in `API Contracts And Deprecation` through the ownership route. A checked client can fail on a call the interpreter still accepts after an annotation change; checker coverage and per-construct runtime gaps are stated by their owners through the ownership routes.

### When The Effect Happens: Timeout, Deadline, And Retry

A caller observes timing as the relation between the call's return or failure and the effect it caused. A timeout bounds how long the caller waits; it is not a statement that the operation had no effect. A deadline budget is the caller's total time allowance across steps; its expiry is observed as the point after which the caller stops waiting, and it does not prove which earlier step completed. A retry is a new call: the callee can observe the same work more than once, and the caller observes extra latency and a possible duplicate. RFC 9110's idempotency semantics describe method-level guarantees, not a particular endpoint's behavior ([RFC 9110 §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2)).

Divergence case: a write is given a 30-second timeout. The service applies the write and the acknowledgement is lost, so the caller observes a timeout failure and retries. The successful path never changed, but the caller now observes a duplicate effect. A timeout value is therefore not evidence that a write was not applied.

Cancellation has the same shape: a cancelled await may already have produced its effect; cleanup in `finally` runs, but it is not a rollback. Task lifetime and cancellation mechanics are stated in `Async Tasks And Cancellation` through the ownership route.

### Side Effects, Cleanup, And Defaults

A call can leave observables outside its return value: a file written before the return, a resource released after a `finally` block or context exit, and a default value used when an option is omitted. CPython 3.11+ evaluates a default once when the `def` statement runs, so a mutable default is shared by every call that omits the argument. That is language semantics, not a style preference.

Divergence case: `def add(item, bucket=[])` appends to the default when no bucket is passed. Two callers that omit the argument observe the first caller's item, even though each call's return value looks correct in isolation. A change that starts relying on the default rather than on a caller-supplied value therefore changes cross-call state without changing the function's signature.

A file-side effect is simpler: a change that writes a record before returning makes the record visible to a later reader even when the return value is unchanged. Cleanup is observable as the release that a later open or read can see; a caller that observes the resource still locked after the call has observed a cleanup difference.

## The Failure-Channel Set

A channel change is caller-visible even when the error value is identical. The set below is the Python surface this page distinguishes.

1. A synchronous `raise` is observed in the caller's frame at the call for the CPython 3.11+ scope. The exception type and its message are the channel.
2. `raise ... from` preserves the original failure as `__cause__`, so the caller can read the chain; `raise ... from None` suppresses the implicit context. This is documented for the 3.11+ scope.
3. A coroutine failure is a caller-visible failure channel. Whether a coroutine failure reaches its caller through `await`, a return, or a dropped task is stated in `Async And Error Boundaries` through the ownership route.
4. `asyncio.CancelledError` is a `BaseException` subclass since 3.8, so `except Exception` does not catch it. A caller that adds or removes a broad `Exception` handler changes what it observes under cancellation even when no other behavior changes. Cancellation delivery and suppression mechanics are stated in `Async Tasks And Cancellation` through the ownership route.
5. A `TaskGroup` exit can raise an `ExceptionGroup` or `BaseExceptionGroup` after one child fails, so the caller observes an aggregate rather than the first exception alone. `TaskGroup` is available from 3.11. Aggregation and sibling-cancellation mechanics are stated in `Async Tasks And Cancellation` through the ownership route.
6. An installed command's behaviour is a consumer-visible surface: a caller that invokes the command from a shell observes its result as a process status rather than as a returned object. Entry-point groups, the record file, and the return-code rule are stated in `Metadata And Declared Surface` through the ownership route.
7. An uncaught exception other than `SystemExit` reaches `sys.excepthook`, which writes the traceback to `sys.stderr`, and the program exits ([Python `sys.excepthook`](https://docs.python.org/3.15/library/sys.html#sys.excepthook)). The channel is documented in the CPython 3.15.2 library reference within the 3.11+ scope. This page states the stderr channel and does not assert a numeric process status.

A `try` boundary contains only the channels it names. It catches an `Exception` subclass, not a `BaseException` such as cancellation, and it does not contain a failure that has already left the frame through a dropped task. Which handler a boundary uses is a project convention; what the handler can contain is the mechanism above.

## Mechanism Versus Convention

The separator decides which statements a change can preserve by choice and which it must preserve because the runtime already fixes them. A mechanism item that belongs to another page is named here only as the consequence this page uses; its rule, bound, and worked case are on the page routed in the ownership section.

Mechanism, a documented behavior the change does not choose:

- An `except Exception` clause does not catch `asyncio.CancelledError`; the cancellation is a `BaseException`.
- A caller of a `TaskGroup` can meet an exception group where a single failure was expected.
- A default value is evaluated once when the `def` runs, so a mutable default is shared across calls.
- An installed command's behaviour is a consumer-visible surface, not an implementation detail.

These mechanism items are bounded by the CPython 3.11+ scope stated with each item; the default-value item is this page's own caller-contract point.

Convention, a project choice the same mechanism does not decide:

- Which exception type a public boundary raises, and whether to translate an implementation error to a project error. The consequence is which handlers a caller can write.
- Whether to re-raise with `raise ... from` or suppress context with `from None`. The consequence is the cause chain a caller reads in a traceback.
- Whether a public name belongs to the documented export surface. The consequence is which callers relying on that surface observe a change.
- Whether to catch narrowly or broadly at a boundary. A broad `except Exception` changes which failures the boundary contains, and it still does not contain cancellation.
- Whether to retry, and with what budget and backoff. The consequence is duplicate risk and caller-visible latency.
- How a timeout or deadline is documented. The consequence is what a caller may infer from expiry.

## Worked Case: Green Checks, A Different Caller Observation

Assume an illustrative library documents `load_rules(path)` as raising `RulesFileMissing` when the rules file is absent. A change replaces that failure with `ConfigLoaderError`, keeps the file-absent condition and the message, and adds a coupled test that expects the new class. The project's checkout suite is green.

```python
class ConfigLoaderError(Exception):
    pass


def load_rules(path):
    try:
        with path.open(encoding="utf-8") as stream:
            return json.load(stream)
    except FileNotFoundError as exc:
        raise ConfigLoaderError(path) from exc
```

Illustrative. An installed consumer still written against the documented promise catches `RulesFileMissing`:

```python
try:
    rules = load_rules(path)
except RulesFileMissing:
    rules = {}
```

The consumer now meets an uncaught `ConfigLoaderError` even though the absence condition and the message are unchanged. The case uses exception chaining, documented for the 3.11+ scope. The ordered read is:

1. Which contract did each green check cover? The coupled test asserted the new class against the checkout import. No check exercised the documented class, and no check ran against the installed wheel.
2. Which import path and environment did the caller use? The consumer imported the installed distribution, not the checkout. Which copy an import resolves is stated in `python-project-reference -> reference/runtime-and-importability.md#src-and-flat-layout-what-each-makes-importable`. The installed artifact is distribution-workspace evidence: which artifact a consumer installed, and whether an editable install counts as consumer evidence, is the question its `Installed State And Consumer Evidence` page answers.
3. Which observation differs? The consumer's handler did not run and the failure escaped at the call. The successful return and the file-absent condition are unchanged; the channel is not.
4. Which owner owns the diagnosis? The public exception promise belongs to `python-project-reference -> reference/api-contracts-and-deprecation.md#what-a-public-promise-covers`; the artifact the consumer installed belongs to the distribution workspace; the copy the import resolved belongs to the runtime page above. This page owns the comparison of the two observations, and the decision to change the promise belongs to [Change Design And Validation](change-design-and-validation.md).

The read reports the observation rather than rewriting the artifact: a green checkout run and a green installed run are different evidence, and neither one substitutes for the caller's own handler.

## Diagnostic Inventory

Each entry names an observable first, then the mechanism that explains it; each is bounded by the mechanism and version stated where that mechanism is introduced.

- A caller's handler stops running after a change that still reports the same condition. The exception type or its base class changed; the successful path did not.
- A caller that relied on a documented public name no longer finds it. The export surface is a caller-visible contract.
- A checked client fails on a call the interpreter still accepts. The annotation narrowed or the return widened; the type path changed independently of the runtime path.
- `except Exception` does not catch a cancellation. `CancelledError` is a `BaseException`; a broad handler is not a cancellation boundary.
- A task-group exit raises an `ExceptionGroup` where a caller expected one exception. The aggregation construct changed the failure type.
- A shell caller observes a different process status after an installed-command change. The installed command is a consumer-visible surface; the entry-point rule is stated in `Metadata And Declared Surface` through the ownership route.
- A timeout is reported and a later reader still sees the write. The timeout bounded the wait, not the effect.
- Two calls share state the first caller set. A mutable default was evaluated once and reused.
- An uncaught failure prints a traceback to stderr. `sys.excepthook` ran; this page asserts no numeric status.

## Limits And Evidence

This page reports documented CPython 3.11+ mechanism from documentation rendered as 3.15.2 and the 3.11 branch where that branch changes the answer, plus cited specification and RFC text; no code, build, install, or probe was executed, so every example is illustrative.

- Runtime and default-value statements hold for CPython 3.11+. `TaskGroup` and exception groups are 3.11+; `CancelledError` became a `BaseException` in 3.8. A statement about one bound does not transfer to another.
- The console-script wrapper is an installer artifact whose version-specific template this page does not assert; the entry-point record and return-code rule belong to the distribution metadata page.
- The uncaught-exception channel is documented, but the numeric process status for an uncaught exception is not stated by the inspected sources. The page states the stderr channel and omits a status value.
- No timeout value, deadline, retry count, backoff, or idempotency guarantee is asserted. RFC 9110 §9.2.2 describes idempotent method semantics, not a particular endpoint.
- No project's API policy, deprecation schedule, compatibility suite, or installed distribution was inspected. A project's documented promise is its own.
- Test design, collection, coverage, checker configuration, dependency resolution, and artifact production are outside this page and are routed below.
- No reader-comprehension measurement exists for this page; its structure and examples are documentary, not a usability claim.

## Ownership And Routing

This page owns the caller-observable contract of a production change: the five surfaces, the failure-channel comparison, the timing and retry distinction, the consumer-mismatch read, and the mechanism-versus-convention separator. It interprets only and authorizes no source, test, dependency, or distribution change.

It does not own the change's project context or validation reach, the public-API promise, async runtime mechanics, source conventions, entry-point metadata, test design, or checker configuration.

- The public-API promise and deprecation channels are stated in `python-project-reference -> reference/api-contracts-and-deprecation.md#what-a-public-promise-covers`.
- Task lifetime and cancellation mechanics are stated in `python-project-reference -> reference/async-tasks-and-cancellation.md#cancellation-at-an-await`.
- Entry-point groups, the record file, and the return-code rule are stated in `python-package-distribution -> reference/metadata-and-declared-surface.md#entry-point-record-wrapper-and-exit-status`.
- Per-construct annotation runtime gaps and typing-construct bounds are stated in `python-source-style-guide -> reference/annotations-and-typing-idioms.md#per-construct-gaps`.
- What a green type check covers and what `py.typed` obliges are stated in `python-project-reference -> reference/quality-scope-and-check-effects.md#the-pytyped-obligation`.
- Whether a coroutine failure reaches its caller through `await`, a return, or a dropped task is stated in `python-source-style-guide -> reference/async-and-error-boundaries.md#await-delivers-the-failure`.
- Which copy of the code an import resolves to is stated in `python-project-reference -> reference/runtime-and-importability.md#src-and-flat-layout-what-each-makes-importable`.
- Which artifact a consumer installed, and whether an editable install is consumer evidence, are questions for the distribution workspace's `Installed State And Consumer Evidence` page; this page records the boundary and states no rule for them.
- Test design, collection, and isolation are stated in `python-project-test-writer -> reference/collection-isolation-and-coverage.md#collection-inputs-and-the-documented-defaults`.
- Quality configuration is stated in `python-quality-workflow -> reference/tool-configuration-and-target-selection.md#ruff-configuration-discovery`, and quality scope and mutation in `python-quality-workflow -> reference/quality-scope-and-mutation.md#five-roles-and-what-each-establishes`.
- Source conventions belong to `python-source-style-guide -> reference/python-source-style-guide.md#separate-hazards-from-conventions`.
- The change's project context, artifact trace, and validation reach belong to [Change Design And Validation](change-design-and-validation.md).

A route is a reading pointer; it grants no operation, tool, edit, permission, sequence, approval, or completion authority.
