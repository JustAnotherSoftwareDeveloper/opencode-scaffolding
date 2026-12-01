# Readable Layout And Control Flow

This page answers what the parser enforces about a file's layout, what a configured
formatter decides, and which rewrites of layout and control flow leave a program's
behavior unchanged: truth tests, operand-returning `or`, short-circuit evaluation,
iteration, and the expansion of dense code. It refuses the adjacent questions of which
formatter, line width, quote style, or rule set a project should adopt and how to
configure one, which belong to the quality workflow, and of where modules and packages
sit in the source tree, which belongs to import resolution. It interprets source
conventions. It selects no tool, width, or setting, and it changes no code.

The distinctions below matter because layout and control flow look like presentation
until a rewrite moves a statement into a different block or evaluates an operand the
original skipped. A change that reads as cosmetic can alter which branch runs, which
side effect happens, or which exception reaches the caller.

## Ordered Inventory

1. Indentation structure is parser-enforced; width, quotes, and wrapping are not.
2. Mixing tabs and spaces fails only when block structure depends on tab width, and the
   failure is `TabError`.
3. A formatter's green result establishes configured layout conformance for the selected
   files and nothing about behavior or rules.
4. A truth test answers one question, and several distinct values answer it the same
   way.
5. `or` and `and` return an operand rather than a normalized `bool`.
6. Short-circuit evaluation decides which operands run, so a rewrite must preserve it.
7. Iteration yields elements from a sequence and keys from a mapping.
8. Mutating a container while iterating it is documented as unreliable for dictionary
   views and discouraged for lists.
9. A dense expression expands safely only when order, conditions, values, and side
   effects survive.
10. A worked expansion, a failure inventory, and the limits of each claim.

## What The Parser Enforces

Python uses leading whitespace to delimit a suite, so indentation is syntax rather than
a style preview. Moving a line one level in or out changes which block owns it, and the
result is a different program or a parse error, not a different presentation. A file's
block structure is therefore not negotiable in the way its width is, and that holds for
every Python version in the family's 3.11+ scope.

The lexer assigns a column to leading whitespace before it compares levels. A tab
advances to the next multiple of eight columns, counting from the left ([Lexical
analysis: indentation](https://docs.python.org/3.15/reference/lexical_analysis.html#indentation)).
An editor that displays a tab as four columns can therefore show two lines as aligned
while the lexer puts them at different columns, and it can show a line as more indented
than the lexer places it. A file that mixes tabs and spaces is not rejected for mixing
as such: it is rejected when the mix makes the block structure depend on the width
assigned to a tab. In that case the lexer raises `TabError`, which is a subclass of
`IndentationError`, and the module is not compiled ([Built-in exceptions:
`TabError`](https://docs.python.org/3.15/library/exceptions.html#TabError)).

That rule is conditional, and the condition is what makes it diagnosable. A file
indented only with tabs or only with spaces never reaches it, which is why tabs are not
banned by the language. The failure surfaces at compile or import time, before any
statement in the module runs, so a test suite that never imports the file cannot reveal
it and a formatter configuration cannot suppress it. The repair is to make the
indentation characters consistent; no width setting changes what the parser accepts.

What the parser does not decide: how many spaces a level uses, the maximum line length,
the quote character for an ordinary string, blank-line placement between definitions, or
whether two statements share a line. Those are convention or configuration questions,
and none of them can produce a `TabError`. A bracketed expression may continue across
lines without a backslash, which is a lexical fact about parentheses, brackets, and
braces rather than a width rule ([Implicit line
joining](https://docs.python.org/3.15/reference/lexical_analysis.html#implicit-line-joining)).

## Configured And Conventional Layout

Publisher guides offer competing numeric choices, and each is a convention inside its
stated scope. PEP 8 gives four spaces per level and 79 columns for code, with a
team-agreed width up to 99 permitted, and Google's guide chooses 80 with exceptions
([PEP 8: Code layout](https://peps.python.org/pep-0008/#code-lay-out); [PEP 8: Maximum
line length](https://peps.python.org/pep-0008/#maximum-line-length); [Google: Line
length](https://google.github.io/styleguide/pyguide.html#s3.2-line-length)). No evidence
here establishes an optimal width, and this page proposes none. Those numbers are
conventions: a project adopts one by stating it and by configuring a formatter to apply
it. The configuration is what the selected files actually receive, so a house guide that
names a different width describes an intention until a tool applies it. What the files
receive is therefore what the configured tool applies, whichever publisher number a guide
names.

For the Ruff formatter, the documented configurable surface is quote style, indentation
style, line endings, and line width (rolling vendor page, read 2026-11-16). A write run
rewrites the selected files in place; a `--check` run exits non-zero without writing when
a selected file would change ([Ruff formatter](https://docs.astral.sh/ruff/formatter/)).
The formatter is not a linter: it does not report rule violations, and its wrapping is
best effort, so a formatter-clean file can still carry a line-length finding. A green
formatter result is a coherent result beside a lint failure, not evidence that one tool
is wrong.

A green formatter run establishes exactly one bounded fact: every selected file already
matches the installed formatter's configured layout, under that formatter version and
configuration. It does not establish that the layout is the project's intended style,
that unselected files conform, that any lint rule is satisfied, or that the code is
readable or correct. It also does not certify that a rewrite preserved behavior, because
the formatter reports layout conformance and nothing else; the sections below describe
rewrites that change behavior while leaving the layout of every line intact.

The formatter's configuration surface, the discovery order for its settings, its version,
and the selection of rules or target versions are configuration facts that a report must
record; this page states no width, quote style, indentation style, rule set, or checker
setting.

## Test The Condition The Domain Means

A condition asks one question: is this value false-valued? For the built-in types, the
false values are `None`, `False`, a zero of any numeric type, an empty string, an empty
container, and an empty `range`; everything else is true ([Truth value
testing](https://docs.python.org/3.15/library/stdtypes.html#truth-value-testing)). An
object supplies its own answer through `__bool__`, or through `__len__` when `__bool__`
is absent; an object with neither is always true. The rule is a property of the type, not
of the variable name, so `if record.label:` and `if record.label is not None:` can take
different branches on the same value.

A worked contrast shows the difference. Suppose `None` means "not supplied" and the empty
string is a deliberate value that a reviewer entered:

```python
def display_label(record: Record) -> str:
    if record.label is not None:
        return record.label
    return "(untitled)"
```

The identity test keeps the empty string and falls back only when the field is absent. The
shorter form folds the two cases together:

```python
def display_label(record: Record) -> str:
    return record.label or "(untitled)"
```

Both functions return a string, so a caller cannot tell the contracts apart from the type.
The second returns the fallback for an empty label, and that is the correct form only if
every false value in this domain means "missing". State that domain rule when choosing
the short form; do not infer it from brevity. When the question is specifically numeric
zero, `remaining == 0` communicates it more precisely than `not remaining`, which also
accepts an empty container and `None`.

Truth testing is not universal across object types. Google's guide records that a NumPy
array with more than one element raises when it is tested implicitly rather than returning
a boolean, because the element-wise answer is ambiguous ([Google: True/False
evaluations](https://google.github.io/styleguide/pyguide.html#s2.14-truefalse-evaluations)).
That is a warning about one library's array type, not a rule about sequences or custom
classes. Before replacing an identity test or an explicit comparison with an implicit
truth test, read the object's `__bool__` or `__len__` contract.

## `or` And `and` Return An Operand

`a or b` evaluates `a` first and returns `a` itself when `a` is true-valued; otherwise it
evaluates `b` and returns that value. `a and b` returns `a` itself when `a` is
false-valued and otherwise returns `b`. Neither operator converts its result to `bool`, so
the value and type a caller receives are the value and type of one operand ([Boolean
operations](https://docs.python.org/3.15/library/stdtypes.html#boolean-operations-and-or-not)).

That has two checkable consequences. A fallback expression is safe only when the fallback
should replace every false value:

```python
token = header and header.strip()
```

When `header` is `None` or an empty string, `token` is that same `None` or empty string,
not `False`, and `header.strip()` was never called. A caller that tests `token` sees the
same branch either way, while a caller that stores, serializes, or compares the value sees
the operand. Wrapping the expression in `bool()` changes what that caller receives and
changes nothing about which branch runs. Pick the form the consumer needs and keep it
consistent.

The second consequence is that a lookup with a fallback collapses absent and
deliberately-false values. `mapping.get(key) or default` cannot distinguish a missing key
from a stored `0`, `""`, or `[]`. Use an explicit membership or identity test when the
stored false value is meaningful, and keep the `or` form when it is not.

## Preserve Short-Circuit Evaluation

`and` and `or` evaluate left to right and stop as soon as the result is decided, so the
right operand may never run. The skipped operand can carry a file read, a network call, a
counter increment, or an exception, which means the same boolean result can hide different
effects. Any rewrite that moves an operand out of its position changes those effects even
when the branch taken is identical.

Consider a cached label with a loader fallback:

```python
label = cached_label or load_label()
```

The loader runs only for a false-valued cache. Extracting it for readability defeats that
condition:

```python
fallback = load_label()
label = cached_label or fallback
```

The branch still selects the cached label, so a test of the returned string passes, but
the loader now runs on every call. The observable is an extra read, an extra request, a
counter that increments, or an exception on a path that previously produced a value. The
same shape appears with attribute access: `invoice is not None and invoice.is_ready`
short-circuits before the attribute is read, while hoisting `invoice.is_ready` into a
variable raises `AttributeError` when `invoice` is `None`.

An expansion preserves short-circuit evaluation when each operand keeps its position
behind the same guard, when the number of evaluations is unchanged, and when a consumed
value is still an operand rather than a normalized boolean. A rewrite that satisfies only
the first two conditions can still change what a caller stores.

## Iterate The Structure The Loop Means

Iteration has a documented meaning per type, and reading the loop as "over the values"
is the most common mismatch. A sequence yields its elements in position order. A mapping
yields keys when it is iterated directly; values require `.values()`, and pairs require
`.items()`, which yields `(key, value)` tuples that a two-name target unpacks
([Mapping types](https://docs.python.org/3.15/library/stdtypes.html#mapping-types-dict);
[Tutorial: Looping
techniques](https://docs.python.org/3.15/tutorial/datastructures.html#looping-techniques)).

A worked contrast makes the difference observable. With `prices = {"ab": 1, "cd": 2}`,
`for key in prices:` binds `"ab"` and `"cd"`, while `for key, value in prices:` binds two
characters of each key and raises nothing, because a two-character string is itself
iterable. The same loop over integer keys raises `TypeError`, because an integer is not
iterable. The failure therefore appears only for some value types, which is why a mistaken
mapping loop can survive a test suite built on one data shape.

The keys, values, and items results are view objects rather than copies, so they reflect
later changes to the mapping instead of a snapshot taken at the moment of the call. That
dynamic behavior is what makes the next section's mutation rule necessary, and it is also
why a view stored for later use shows the dictionary's current contents.

## Mutation While Iterating

Iterating a dictionary's views while adding or deleting entries is documented as
unreliable: it "may raise a `RuntimeError` or fail to iterate over all entries"
([Dictionary view
objects](https://docs.python.org/3.15/library/stdtypes.html#dictionary-view-objects)).
Both outcomes are documented, and neither is guaranteed, so a single successful run does
not establish that the loop is safe. The CPython tutorial gives the corresponding guidance
for lists: changing a list while looping over it is tempting, and it is often simpler and
safer to build a new list instead ([Tutorial: Looping
techniques](https://docs.python.org/3.15/tutorial/datastructures.html#looping-techniques)).
That second statement is guidance rather than a language prohibition, so it describes a
risk rather than an error the interpreter must raise.

Two substitutions follow from the documented behavior and are conventional rather than
required. Iterating a snapshot, such as `list(mapping.items())`, removes the view's
coupling to the live dictionary, at the cost of copying the entries; a key deleted after
the snapshot still raises `KeyError` when the body looks it up. Collecting additions and
deletions and applying them after the loop keeps the iteration over a stable structure.
Building a new list, which the tutorial names directly, avoids both problems for a
sequence.

The bounds of this section are worth stating because the sources are uneven. The
dictionary statement covers views and names two possible outcomes; the list statement is
guidance; this page found no inspected statement about mutating a set or a generator
during iteration, and therefore asserts none.

## Expand Dense Code Without Changing Decisions

Expansion is a layout change, and it is safe only when the expression's decisions survive
it. Here is a compact workflow whose two conditions are easy to merge by accident:

```python
invoice = build_invoice(customer, line_items, tax_rate) \
    if customer.is_active else None

if invoice: send(invoice); record_sent(invoice)
```

An expansion that keeps both decisions separate is easier to scan:

```python
if customer.is_active:
    invoice = build_invoice(customer, line_items, tax_rate)
else:
    invoice = None

if invoice:
    send(invoice)
    record_sent(invoice)
```

The first condition decides whether to build; the second decides whether to send and
record, and it tests the built value rather than the customer. If an active customer's
builder returns a false-valued invoice, the original code sends nothing, and so does the
expansion. Moving `send` and `record_sent` under `customer.is_active` would change that
case, and it is a different change from reformatting.

The conditional expression itself evaluates exactly one branch, so the expansion must
keep `build_invoice` inside the active-customer branch as well. Pulling the call above the
conditional, for instance to name its result, runs the builder for inactive customers and
can raise or perform a side effect the original avoided. That is the short-circuit rule
from the previous section applied to a conditional expression rather than to `and` or
`or` ([Conditional
expressions](https://docs.python.org/3.15/reference/expressions.html#conditional-expressions)).

Check an expansion against four properties: which expressions evaluate and how often,
the order in which they evaluate, the values and types produced, and the side effects and
exceptions they can raise. A diff that satisfies all four is behavior-preserving as far as
this page can establish; one that changes any of them needs a statement of the intended
behavior change before it is reviewed as layout. Splitting a same-line compound statement
into separate lines satisfies the four properties, while merging two calls behind one
condition does not.

## What Fails

Each entry names a change and the observable that identifies it.

- One line of a block is indented with a tab and a sibling with spaces, in a way that
  makes the level depend on tab width: the module raises `TabError` at compile or import,
  and a handler for `IndentationError` catches it.
- A dense conditional is expanded by hoisting its call above the branch: the call now
  runs for the case that previously skipped it, and its side effect or exception appears
  on a path that had produced a value.
- `x or default` is used where an empty string, zero, or empty container is a real value:
  the fallback replaces the stored value, and only a consumer that inspects the value
  notices the difference.
- An operand of `and` or `or` is extracted into a variable for readability: the skipped
  lookup, request, or attribute access runs on every call, and a `None` guard can become
  an `AttributeError`.
- `a and b` or `a or b` is wrapped in `bool()` for tidiness: branch selection is
  unchanged, but a consumer that stored or serialized the operand now receives `True` or
  `False`.
- `not value` replaces an explicit test where zero, empty, and absent are different
  cases: the branch that treats an empty container as a real value is no longer
  reachable.
- A dictionary is iterated with `for key, value in mapping`: two-character string keys
  unpack silently into characters, and integer keys raise `TypeError`, so the defect
  depends on the key type.
- Entries are deleted or added while a view is being iterated: the loop raises
  `RuntimeError` or finishes without visiting every entry, and the outcome can differ
  between runs.
- A list is modified while it is being looped over: the sequence of visits no longer
  matches the list's contents, and the tutorial's remedy is a new list rather than an
  in-place edit.
- An array with more than one element is used directly as a condition: the condition
  raises instead of taking a branch, because the element-wise answer is ambiguous.

## Limits And Evidence

This page reports documented mechanism from the CPython 3.15.2 language and library
reference, the CPython tutorial, PEP 8, Google's guide, and the Ruff formatter page, all
as inspected on 2026-11-16; no interpreter, formatter, or test was run for it, so every
code fragment is illustrative and every outcome is the documented one rather than an
observed one.

- The `TabError` rule holds for Python 3.11+ and is conditional: only a tab-and-space mix
  whose meaning depends on tab width is rejected, and the exception's subclass relation
  to `IndentationError` is a library-reference statement.
- Formatter statements hold for the installed formatter version and the invocation mode,
  and the vendor page is rolling, so a setting name read here can change in a later
  release. Configuration resolution and version selection belong to the quality
  workspace.
- Truth-value rules hold for the built-in types; a class that defines `__bool__` or
  `__len__` supplies its own answer, and the NumPy warning is a library-specific
  consequence of element-wise semantics.
- The mapping-iteration rule covers dictionary views and names two possible outcomes;
  the list statement is tutorial guidance, not a prohibition, and no claim is made here
  about mutating a set or a generator.
- The expansion properties are a reasoning checklist, not a proof: they establish what a
  reviewer must preserve, and no measurement here shows that a particular rewrite
  preserves it.
- This page reports no reader-comprehension measurement, and it selects no width, quote
  style, rule, tool, or target version. A style convention is not evidence that code
  reads better to a person.

## Ownership And Routing

This page owns source layout and control-flow conventions: what the parser enforces, what
a formatter's result establishes, and which rewrite conditions preserve behavior. It owns
no tool configuration, import mechanism, callable binding, or API promise, and it
authorizes no edit.

- Ruff and Pyright configuration resolution, rule selection, target inference, and
  invocation are stated in `python-quality-workflow -> reference/tool-configuration-and-target-selection.md#ruff-configuration-discovery`,
  the `Tool Configuration And Target Selection` page.
- The evidence order for a style conflict and the bound on a green lint or type-check run
  are stated in [Method And Decision Order](python-source-style-guide.md).
- Whether a proposed rewrite is an API change rather than a style change is decided by
  the public-API owner at
  `python-project-reference -> reference/api-contracts-and-deprecation.md#what-a-public-promise-covers`.
- Source-tree and package placement, `sys.path` order, and what a checkout makes
  importable are stated at
  `python-project-reference -> reference/runtime-and-importability.md#src-and-flat-layout-what-each-makes-importable`.
- Callable binding, default evaluation, class-attribute sharing, and copy depth are
  stated in [Functions, Classes, And State](functions-classes-and-state.md).
- Name roles and import forms are stated in [Names And Imports](names-and-imports.md).

A route is a reading pointer; it grants no operation, tool, edit, permission, sequence,
approval, or completion authority.
