# Logging And Records

This page answers which stage of the CPython standard-library logging pipeline
produced an output, why one event can appear twice, and why a field can
disappear between the call site and the output. It treats the CPython `logging`
module as documented for Python 3.11 and later, with the inspected pages
rendered as 3.15.2. It refuses the adjacent questions: which configuration
source supplied a value or whether a value may be emitted at all, whether a
blocking handler stalls an event loop, and whether a failure must reach the
caller rather than be recorded. It states mechanisms only. It recommends no
logging design and selects no library, schema, vendor, or retention policy.

The mechanisms are listed in the order in which each one can remove or duplicate
an event the previous one accepted. The order is for reasoning, not a sequence to
run.

1. Logger hierarchy and effective-level inheritance.
2. Acceptance by the originating logger's level and filters.
3. Propagation to ancestor handlers, with ancestor levels and filters bypassed.
4. Handler level and handler filters.
5. Record construction: the field set, `msg` and `args`, `getMessage()`, `extra`.
6. Message assembly and the formatter's field set.
7. Destination state before any configuration.
8. Declarative configuration and its documented error conditions.
9. Library versus application handler ownership.

## Hierarchy And Effective Level

In CPython 3.11 and later, loggers are named objects in a dot-separated
hierarchy. `getLogger("app.worker.jobs")` belongs under `app.worker`, which
belongs under `app`; the top of the chain is the root logger, returned by
`getLogger()` with no name. Parentage follows the name, not module or class
structure, so one module can log under two trees and two modules can share one
logger object.

In CPython 3.11 and later, a logger without an explicit level uses an ancestor's
level. The effective-level search starts at that logger and walks parents until
it finds an explicit level, which becomes the threshold. The root logger always has an explicit level,
`WARNING` by default. Because the search stops at the first explicit level,
setting `app.worker` to `DEBUG` changes the threshold for `app.worker.jobs` even
when the child sets nothing. Filters are not part of this search; only levels are
inherited.

In the same scope, the effective level is compared with the call level. A call
below it returns before a `LogRecord` is created, so no handler, formatter, or
later configuration can recover the event. The observable is a missing record whose
cause is a threshold rather than a destination ([CPython
logging](https://docs.python.org/3/library/logging.html); [Logging
HOWTO](https://docs.python.org/3/howto/logging.html)).

## Propagation And The Handler Chain

In CPython 3.11 and later, when a record is created, the originating logger's
level and filters have applied and the record then walks the chain. The handlers
attached to that logger run, then the walk repeats for each parent while
`propagate` is true. Every logger in the
walk runs its handlers; a logger with no handlers contributes nothing but does
not end the walk.

In CPython 3.11 and later, the rule that decides most duplicate and
missing-output questions is that a passed record goes directly to an ancestor's
handlers. The ancestor logger's
level and filters are not consulted; only the handlers' own levels and filters
run. The originating logger's level and filters did apply. So a logger set
explicitly to `INFO` passes an `INFO` record through a root logger whose own
level is `WARNING`, provided the root handler's own level admits it.

Within that scope, a handler's level or filter can still drop the record. That
drop occurs at that handler, and the walk continues to the remaining handlers.

In CPython 3.11 and later, one record can reach two handlers when a handler is
attached to the originating logger and another is attached to any ancestor. That is the duplicate, and it is
a property of the chain rather than of the formatter. Setting `propagate = False`
ends the walk after the current logger's handlers; it does not remove handlers
already attached to that logger. The same `LogRecord` object reaches each
handler, so handlers see one record, not copies
([CPython logging, `propagate`](https://docs.python.org/3/library/logging.html#logging.Logger.propagate)).

For the same scope, if the walk finishes without finding any handler, the module
falls back to `logging.lastResort`, a `WARNING`-level handler that writes to
`sys.stderr`. Attaching a `NullHandler` counts as finding a handler and therefore
suppresses that fallback, without setting `propagate` to false.

These rules hold for the CPython 3.11+ `logging` module. A framework that
replaces the logger or handler classes can define a different chain, and its own
documentation then governs.

## Record Content

A `LogRecord` is a fixed set of attributes plus whatever the caller adds. The
field groups below are the ones a formatter or a diagnostic can rely on in
CPython 3.11+ ([CPython logging, `LogRecord` attributes](https://docs.python.org/3/library/logging.html#logrecord-attributes)):

- `name`, `levelno`, `levelname`: the logger name and the numeric and named
  level at the call.
- `pathname`, `lineno`: the call site.
- `msg`, `args`, `getMessage()`: the format string, its arguments, and the
  merged message.
- `extra` keys: caller-supplied attributes added to the record.

In that scope, `msg` is the template and `args` the arguments; `getMessage()`
merges the two into the message a formatter renders.

`extra` adds keys to the record's attribute set. The module documents that those
keys must not collide with the record's built-in attribute names, so `name` or
`levelname` as an `extra` key is a contract violation rather than a second field.
A distinct key that the formatter names avoids that collision.

In CPython 3.11 and later, the record carries no trace identifier, no span
identifier, and no wire format.
A correlation value exists only if the application places it in `extra`, in a
filter, or in an adapter, and it travels only as far as the handler that
serializes it. Cross-process correlation is outside this mechanism and outside
the standard library.

## Message Assembly And The Formatter Field Set

For CPython 3.11 and later, the standard library has no structured-log schema.
Structured output is assembled: the caller builds a message that already
contains the structure, and a formatter renders that message. The Logging
Cookbook's example wraps the event in an object whose `__str__` returns the
message followed by a JSON object, then logs it as the message. The record still
holds `msg` and `args`; the JSON exists only inside the string the formatter
renders ([Logging Cookbook](https://docs.python.org/3/howto/logging-cookbook.html)).

That recipe carries its own version bound: the cookbook notes that the order of
items may differ according to the Python version used. A consumer that parses
the line as JSON is unaffected by key order; text comparison, hashing, or a
regular expression over the line is not.

In CPython 3.11 and later, a supplied `fmt`, or a `Formatter` subclass that
overrides `format()`, defines the field set. A field the formatter does not name
never appears, even when the record carries it.

The absence of a built-in schema is an inspection result for the
standard-library pages used here, not a claim that no logging library in the
ecosystem provides one.

## Destination State Before Configuration

In CPython 3.11 and later, the module documents that no destination is set for
any logging message at import. The two call styles then take different paths.

In that scope, the module-level functions `debug()`, `info()`, `warning()`,
`error()`, and `critical()` check that state. When no destination is set at the
root, they call `basicConfig()`, which installs a console handler on `sys.stderr`
with a default format. A module-level call therefore produces output without
explicit configuration.

In that scope, a call on a named logger does not use that module-level fallback.
With `propagate=True` it walks to the root; when no handler exists on the chain,
`lastResort` handles `WARNING` and above on `sys.stderr`, and lower levels are
dropped before any handler. Before configuration, therefore, a named logger's
`WARNING` can appear while its `INFO` never does. Those are two different
defaults, not a filter difference.

A later convenience call does not replace an established configuration; the
module-level fallback runs only when no destination is set at the root
([CPython logging, `basicConfig`](https://docs.python.org/3/library/logging.html#logging.basicConfig)).

## Declarative Configuration And Its Error Bounds

In CPython 3.11 and later, `logging.config.dictConfig` applies a dictionary. It
requires `version` (the value `1`) and accepts `formatters`, `filters`,
`handlers`, `loggers`, `root`, and `incremental`. A handler entry requires
`class` and may carry `level`, `formatter`, and `filters`. A logger entry may
carry `level`, `propagate`, `filters`, and `handlers`.

In that scope, `incremental` defaults to `False`, and in that mode the call
applies the configuration in full, replacing the existing tree. An incremental
call applies only the level and propagation settings it is documented to apply;
it does not rebuild the tree.

The documented error conditions are part of the mechanism, because a
configuration typo is not a silent no-op. An invalid level, a non-boolean
`propagate`, a handler with no destination id, an incremental call that names a
handler id that does not exist, an invalid logger name, and an object the
configurator cannot resolve are configuration errors. The call raises an error,
so process output is not evidence about the configured tree until the failure is
read.

In CPython 3.11 and later, `logging.config.fileConfig` reads an INI file and has
a separate default that changes the tree: `disable_existing_loggers=True`. After that call, an existing
non-root logger that the configuration does not name, and that is not a
descendant of a named logger, is disabled. A disabled logger's calls do nothing.
Passing `disable_existing_loggers=False` leaves those loggers enabled; the
documentation states that the `True` default exists for backward compatibility.
This is the mechanism behind a library logger that works before application
configuration and goes silent after it
([CPython `logging.config`](https://docs.python.org/3/library/logging.config.html)).

Filters may be supplied as instances from Python 3.11, the lower bound of this
page's scope, so a configuration that relies on an instance filter has a 3.11
floor. The same configuration section accepts other filter forms.

These are parsing and application rules. They state nothing about throughput,
handler destinations, or whether the chosen tree suits a project.

## Library And Application Responsibility

For CPython 3.11 and later, the documentation assigns configuration to the
application: adding handlers, formatters, and filters is the application
developer's responsibility, not the library developer's. A library is advised to
add only a `NullHandler` to its loggers and not to log to the root logger.

In CPython 3.11 and later, `NullHandler` is a no-op. `handle()` and `emit()` do
nothing, `createLock()` returns `None`, and it formats nothing
([CPython `logging.handlers`](https://docs.python.org/3/library/logging.handlers.html#logging.NullHandler)).
Its effect is positional rather than filtering: because it is a handler, the
propagation walk finds one and does not fall back to `lastResort`. It does not
set `propagate=False`, so an application handler on an ancestor still receives
the library's record.

In that scope, the combination is the point. The library contributes named
loggers and no destination; the application decides where records go and at what
level. A
library that adds its own stream handler writes without the application's
configuration, and a library that sets its own logger level places an explicit
level in the application's inheritance chain, which the application must then
override. The rule is advisory documentation, not enforcement: nothing in the
module prevents a library from attaching handlers. The observable failures are a
library that writes to `stderr` on import, and a library logger that stays silent
after the application configures its own tree.

## Worked Cases

### Case 1: One Event, Two Outputs

The configuration below is illustrative and was not executed. It creates the
duplicate through the handler chain, not through the formatter.

```python
import logging

logging.basicConfig()                       # root: one stderr handler
logger = logging.getLogger("app.worker")
logger.setLevel(logging.INFO)               # the origin accepts INFO
logger.addHandler(logging.StreamHandler())  # a second handler, same stream

logger.info("checkout.completed")           # two lines
```

The CPython 3.11+ call below is accepted because `app.worker` has an explicit
`INFO`. Without that `setLevel`, the effective level would be the root's
`WARNING` and no record would be created at all. The originating logger's
handler emits once. Propagation then passes the record directly to the root
logger's handler, which emits again. The root logger's `WARNING` level is not
consulted during that pass; the root handler's own level admits the record. The
walk found handlers, so `lastResort` is not involved.

Three variations isolate the cause:

- Setting the root handler to `WARNING` drops only the second copy, at the
  handler.
- Setting `logger.propagate = False` drops only the second copy, at the chain
  boundary; the logger's own handler still runs.
- Removing the logger's own handler leaves one copy, at the root.

The diagnostic is a listing of each logger from the named one to the root, its
`propagate` value, and every attached handler with its level and filters. The
duplicate exists where two of those handlers are reachable for one record.

### Case 2: A Field That Never Reaches The Output

In CPython 3.11 and later, the snippet below assumes a fresh process, a logger
at `INFO`, and no other handler, so the formatter is the only variable. It loses
the field silently. It is illustrative and was not executed.

```python
logger = logging.getLogger("app.worker")
logger.setLevel(logging.INFO)

formatter = logging.Formatter("%(levelname)s %(message)s")
handler = logging.StreamHandler()
handler.setFormatter(formatter)
logger.addHandler(handler)

logger.info("checkout.completed", extra={"request_id": "r-7"})
# INFO checkout.completed
```

The record carries `request_id`; the formatter's field set names `levelname` and
`message` only, so the field is not rendered. The field disappeared at the
formatter, not at the call and not at the handler.

A formatter that overrides `format()` and builds a dictionary by hand has the
same exposure. Its key list is the field set, so a key it does not copy is absent
regardless of what the record holds.

## Diagnostic Inventory

Each entry maps an observable to the CPython 3.11+ mechanism that can produce it
and to the check that discriminates it. The earliest matching observable is the
one that identifies the cause; later entries can describe symptoms that coexist
with it.

- **The same event appears twice with identical content.** A handler is attached
  at the originating logger and another on an ancestor, and propagation is on.
  The check is a listing of every logger up the chain with its handlers and
  `propagate` value.
- **The event reaches one handler but not another.** A handler level or handler
  filter dropped it. The discriminating check compares each handler's level and
  filters; the ancestor logger's own level is not part of that pass.
- **A named logger's `INFO` is absent while its `WARNING` appears before
  configuration.** No handler was found, and `lastResort` handled `WARNING` and
  above. The relevant state is the root handlers and `logging.lastResort`.
- **A module-level call produced output with no configuration.** `basicConfig()`
  installed a `stderr` handler on first use. The observable state is the root
  handlers after the call.
- **The event was accepted but is absent at every handler.** The originating
  logger's effective level is above the call. The check walks parents to the
  nearest explicit level, where the root is `WARNING` by default.
- **A custom field is missing from the output.** The formatter's field set does
  not name it. The comparison is between the `extra` keys and the `fmt` or
  `format()` key list.
- **A library logger goes silent after application configuration.**
  `fileConfig` disabled unnamed loggers through its default. The observable is
  which loggers the configuration names and which are disabled.
- **A library writes `WARNING` to `stderr` before configuration.** No handler
  exists on the chain, so `lastResort` emitted it; no `NullHandler` was attached.
  The observable is the presence of a `NullHandler` and of root handlers at
  import.
- **A `dictConfig` call fails.** One of the documented error conditions was hit.
  The raised error and the offending level, id, or name identify the condition;
  process output does not.
- **JSON keys appear in a different order between environments.** The assembled
  message's order is version-dependent. Parsed-object comparison is unaffected;
  text comparison over the line is not.

## Limits And Evidence

This page reports documented mechanism from the CPython `logging`,
`logging.config`, and `logging.handlers` documentation for Python 3.11 and
later, inspected as rendered for 3.15.2; no logger tree, configuration file,
handler, or formatter was executed, so both worked cases are illustrative.

- The standard library defines no log schema, no wire format, no trace or span
  field, and no retention or vendor contract. The structured-logging material is
  one cookbook recipe, and the absence of a built-in schema is an inspection
  result for the pages read.
- `dictConfig` failures are stated as the documented conditions. This page does
  not assert message text, and does not assert whether a failed call leaves a
  fully applied or a partial tree.
- `fileConfig`'s default and its backward-compatibility rationale are
  documentation statements. The configuration choice remains the application's.
- The `extra` collision rule is the documented prohibition. Which value wins
  after a collision is not asserted here.
- CPython 3.11+ is the bound. Alternative implementations and third-party
  logging frameworks can change the hierarchy, propagation, or formatting
  behaviour, and their documentation must be consulted separately.
- The page owns the standard-library mechanic. It makes no recommendation about
  log content, levels, destinations, or retention, and it selects no library.

## Ownership And Routing

This page owns the hierarchy, propagation, record-content, and formatting
mechanic; it does not restate it as a rule on another page. Each adjacent
question has one reading pointer:

- Which configuration source supplied a value, whether that value may be
  emitted, and how an output route should mask it: [Configuration, Secrets, And
  Data Boundaries](configuration-secrets-and-data-boundaries.md#masking-belongs-to-one-serializer).
- Whether a handler that writes to a slow or remote stream blocks an event loop:
  [Async Tasks And Cancellation](async-tasks-and-cancellation.md#blocking-work-and-blocking-logging).
- What public promise an API and its deprecation make: [API Contracts And
  Deprecation](api-contracts-and-deprecation.md#what-a-public-promise-covers).
- Whether a handled failure must instead be raised, translated, or allowed to
  reach the caller is a production-change decision; deciding it belongs to the
  `python-project-writer` operation, which owns the failure channel at a
  caller-observable boundary.

A route is a reading pointer only. It grants no operation, tool, edit,
permission, sequence, approval, or completion authority, and it does not make
this page's mechanism a decision about a project.
